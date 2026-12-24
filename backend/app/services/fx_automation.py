"""Paper-only FX breakout strategy. Decisions use completed minutes and later executable ticks."""
import asyncio
import logging
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import delete, func, or_, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.dialects.postgresql import insert

from app.core.config import settings
from app.services.fx_rules import PROFILES, allocation, boundary, failed_breakout, legs, trend_confirmed
from app.db.locks import JOB_LOCK_NAMESPACE
from app.db.session import AsyncSessionLocal, engine
from app.models import FxAccount, FxMinute, FxTrade
from app.services.fx import POLICY, ZERO, notional, profit, settle
from app.services.fx_quotes import prices

logger = logging.getLogger(__name__)
NY = ZoneInfo("America/New_York")
WINDOW = 15
TICK = D("0.00000001")
LOCK = 4_100_008
RULES = PROFILES[settings.hf_fx_strategy]


def fraction(key):
    return D(str(POLICY[key])) / 100


def current(q, now):
    return (q is not None and q.source == "stream" and q.usable(now)
            and now - q.as_of <= timedelta(seconds=30)
            and (not q.conversion_at or now - q.conversion_at <= timedelta(seconds=30)))


def session_block(now):
    local = now.astimezone(NY)
    if local.weekday() == 5 or (local.weekday() == 6 and local.hour < 18) or (local.weekday() == 4 and local.hour >= 15):
        return "Weekend entry pause"
    if 16 <= local.hour < 18:
        return "New York rollover pause"
    return None


def candidate(q, history, now):
    """Two consecutive observations must break the prior range, with a later confirmation."""
    if not current(q, now) or q.as_of < now.replace(second=0, microsecond=0):
        return None, "Waiting for a fresh Tiingo quote and USD conversion"
    spread = q.ask - q.bid
    if spread <= 0 or spread / q.bid * 10000 > POLICY["max_spread_bps"]:
        return None, "Spread outside the entry limit"
    if len(history) != WINDOW or any(q.pair not in row for row in history):
        return None, "Building 15 consecutive minutes of prices"
    try:
        mids = [D(row[q.pair]) for row in history]
    except (ArithmeticError, TypeError, ValueError):
        return None, "Invalid price history"
    if any(not mid.is_finite() or not D("0.0001") <= mid <= 10000 for mid in mids):
        return None, "Invalid price history"
    high, low = max(mids[:-2]), min(mids[:-2])
    if min(mids[-2:]) > high and q.bid > high:
        side, entry, direction = "long", q.ask, 1
    elif max(mids[-2:]) < low and q.ask < low:
        side, entry, direction = "short", q.bid, -1
    else:
        return None, "No confirmed breakout"
    move = (entry - mids[0]) * direction
    if move < max(spread * 3, entry * D("0.0003")) or move > entry * D("0.01"):
        return None, "Move too small after costs or above the chase limit"
    if abs(entry - mids[-1]) > entry * D("0.001"):
        return None, "Price moved too far since confirmation"
    distance = max(entry * D("0.0025"), high - low, spread * 5)
    if distance > entry * D("0.008"):
        return None, "Range too wide for the stop budget"
    return (move / distance, side, entry, distance), None


def exit_reason(t, q, now, history=()):
    if t.origin != "automatic" or not current(q, now) or q.as_of <= t.entry_as_of:
        return None
    long = t.side == "long"
    if (q.bid <= t.stop_price if long else q.ask >= t.stop_price):
        return "stop_loss"
    if (q.bid >= t.target_price if long else q.ask <= t.target_price):
        return "take_profit"
    local = now.astimezone(NY)
    if local.weekday() == 4 and local.hour >= 16:
        return "weekend"
    if now - t.opened_at >= timedelta(hours=POLICY["max_hours"]):
        return "time_limit"
    if failed_breakout(t, history, now):
        return "failed_breakout"
    return None


async def minute_history(session, board, now):
    minute = now.replace(second=0, microsecond=0)
    marks = {q.pair: str((q.bid + q.ask) / 2) for q in board.values()
             if current(q, now) and q.as_of >= minute}
    if marks:
        stmt = insert(FxMinute).values(minute=minute, prices=marks)
        # Keep the most recent sample for each pair within the running minute.
        await session.execute(stmt.on_conflict_do_update(index_elements=["minute"],
            set_={"prices": FxMinute.prices.op("||")(stmt.excluded.prices)}))
    start = minute - timedelta(minutes=60 if RULES.trend else WINDOW)
    rows = list(await session.scalars(select(FxMinute).where(FxMinute.minute >= start,
        FxMinute.minute < minute).order_by(FxMinute.minute)))
    if minute.minute == 0:
        await session.execute(delete(FxMinute).where(FxMinute.minute < minute - timedelta(days=1)))
    await session.commit()
    if any(not isinstance(row.prices, dict) for row in rows):
        return []
    # A gap restarts the warmup. Never treat an irregular series as a full window.
    consecutive = []
    for i, row in enumerate(reversed(rows), 1):
        if row.minute != minute - timedelta(minutes=i):
            break
        consecutive.append(row.prices)
    return list(reversed(consecutive))


async def cycle_account(session, owner, board, history, *, now=None, observed_at=None):
    account = await session.scalar(select(FxAccount).where(FxAccount.owner_id == owner)
        .with_for_update(skip_locked=observed_at is not None).execution_options(populate_existing=True))
    if account is None or (observed_at and account.last_cycle_at and account.last_cycle_at >= observed_at):
        return
    owned = FxTrade.owner_id == owner
    # A disconnected or superseded pass must never place late orders.
    if observed_at and (datetime.now(timezone.utc) - observed_at).total_seconds() > 30:
        return
    opened = list(await session.scalars(select(FxTrade).where(owned, FxTrade.closed_at.is_(None))
                                        .execution_options(populate_existing=True)))
    started = now or datetime.now(timezone.utc)
    day = started.replace(hour=0, minute=0, second=0, microsecond=0)
    cutoff = started - timedelta(minutes=POLICY["cooldown_minutes"])
    realized, today, closed_pairs = (await session.execute(select(
        func.coalesce(func.sum(FxTrade.realized_usd), 0),
        func.coalesce(func.sum(FxTrade.realized_usd).filter(FxTrade.closed_at >= day), 0),
        func.array_agg(FxTrade.pair).filter(FxTrade.closed_at >= cutoff),
    ).where(owned, FxTrade.closed_at.is_not(None)))).one()
    recent = set(closed_pairs or [])
    # No more I/O until we have checked all the prices and sized the orders.
    now = now or datetime.now(timezone.utc)
    if account.last_cycle_at and now <= account.last_cycle_at:
        return
    if observed_at and observed_at.replace(second=0, microsecond=0) != now.replace(second=0, microsecond=0):
        history = []
    exits = []
    for trade in opened:
        q = board.get(trade.pair)
        reason = exit_reason(trade, q, now, history)
        if reason:
            settle(trade, q, now, reason)
            exits.append(trade.pair + " " + reason)
            recent.add(trade.pair)
            realized += trade.realized_usd
            today += trade.realized_usd
    opened = [t for t in opened if not t.closed_at]
    balance = account.starting_cash + realized
    equity, gross = balance, ZERO
    currencies, directional = Counter(), Counter()
    taken = set()
    missing = []
    for t in opened:
        q = board.get(t.pair)
        taken.add(t.pair)
        if not current(q, now) or q.as_of < t.entry_as_of:
            missing.append(t.pair)
            continue
        equity += profit(t, q)
        value = notional(t.pair, t.units, q.bid if t.side == "long" else q.ask, q)
        gross += value
        bought, sold = legs(t.pair, t.side)
        directional[bought, 1] += value
        directional[sold, -1] += value
        for currency in (t.pair[:3], t.pair[3:]):
            currencies[currency] += value

    daily_floor = balance - today - account.starting_cash * fraction("daily_loss_pct")
    halted = (account.diagnostics or {}).get("halted_day") == day.date().isoformat()
    if not missing and (equity <= 0 or equity <= daily_floor):
        halted = True
    paused = session_block(now)
    if account.trading_mode == "manual":
        paused = "Manual mode. Existing automatic exits remain active."
    elif missing:
        paused = "Missing current prices for " + ", ".join(missing)
    elif halted:
        paused = "Daily loss limit reached. New entries pause until 00:00 UTC."
    elif max(currencies.values(), default=ZERO) > equity * fraction("max_currency_pct"):
        paused = "Existing currency exposure above the limit"
    elif gross >= equity * fraction("max_gross_pct"):
        paused = "Gross exposure limit reached"
    elif len(taken) >= POLICY["max_positions"]:
        paused = "Position limit reached"
    rejected, ranked, entries = Counter(), [], []
    if not paused:
        for pair, quote in board.items():
            if pair in taken or pair in recent:
                rejected["Already held or in cooldown"] += 1
                continue
            signal, reason = candidate(quote, history[-WINDOW:], now)
            if signal and RULES.trend and not trend_confirmed(history, pair, signal[1]):
                signal, reason = None, "Waiting for hourly trend confirmation"
            if signal:
                ranked.append((signal, pair))
            else:
                rejected[reason] += 1
    for (score, side, price, distance), pair in sorted(ranked, reverse=True):
        if len(taken) >= POLICY["max_positions"]:
            break
        q = board[pair]
        base, counter = pair[:3], pair[3:]
        budget = allocation(equity, gross, currencies, directional, pair, side, RULES.shared, POLICY)
        cost = D(1) if base == "USD" else q.ask * q.usd_ask
        units = int(min(budget / cost, equity * fraction("risk_pct") / (distance * q.usd_ask), 1_000_000))
        # Rounding and the spread buffer can leave a few dollars of unused
        # capacity. Do not spend a position slot on a residual allocation.
        if units < 1 or units * cost < equity * fraction("min_pair_pct"):
            rejected["Currency or account exposure limit"] += 1
            continue
        sign = 1 if side == "long" else -1
        trade = FxTrade(owner_id=owner, pair=pair, side=side, units=units, request_id=uuid4(),
            entry=price, entry_source=q.source, entry_as_of=q.as_of, opened_at=now, origin="automatic",
            stop_price=(price-sign*distance).quantize(TICK), target_price=(price+sign*distance*2).quantize(TICK),
            signal={"strategy": POLICY["strategy"], "move_in_stop_units": str(round(score, 4)),
                    "profile": settings.hf_fx_strategy,
                    "failure_level": str(boundary(history, pair, side)) if RULES.failed_exit else None,
                    "first_mid": history[-WINDOW][pair], "confirmed_mid": history[-1][pair],
                    "bid": str(q.bid), "ask": str(q.ask), "usd_ask": str(q.usd_ask)})
        value = cost * units
        post_equity = equity + profit(trade, q)
        if post_equity <= daily_floor:
            rejected["Spread would reach the daily loss limit"] += 1
            continue
        if (gross + value > post_equity * fraction("max_gross_pct")
                or max(currencies.values(), default=ZERO) > post_equity * fraction("max_currency_pct")
                or max(currencies[base], currencies[counter]) + value > post_equity * fraction("max_currency_pct")):
            rejected["Insufficient headroom after spread"] += 1
            continue
        session.add(trade)
        equity = post_equity
        gross += value
        bought, sold = legs(pair, side)
        directional[bought, 1] += value
        directional[sold, -1] += value
        currencies[base] += value
        currencies[counter] += value
        taken.add(pair)
        entries.append(pair)
    account.last_cycle_at = now
    account.diagnostics = dict(paused=paused, entries=entries, exits=exits, reasons=dict(rejected),
        minutes=min(len(history), WINDOW), trend_minutes=len(history), profile=settings.hf_fx_strategy, fresh=sum(current(q, now) for q in board.values()),
        halted_day=day.date().isoformat() if halted else None)
    await session.commit()
    logger.info("fx_account_checked mode=%s fresh=%s minutes=%s entries=%s exits=%s paused=%s",
                account.trading_mode, account.diagnostics["fresh"], len(history), len(entries), len(exits), paused)


async def run_once(factory=AsyncSessionLocal):
    async with factory() as session:
        # Elect one sampler per transaction. No idle connection is held for a
        # separate advisory lock while waiting for the pooler to serve the job.
        if not await session.scalar(text("SELECT pg_try_advisory_xact_lock(:namespace, :key)"),
                                    {"namespace": JOB_LOCK_NAMESPACE, "key": LOCK}):
            return
        active = select(FxTrade.owner_id).where(FxTrade.closed_at.is_(None), FxTrade.origin == "automatic")
        owners = list(await session.scalars(select(FxAccount.owner_id).where(or_(
            FxAccount.trading_mode == "automatic", FxAccount.owner_id.in_(active)))
            .order_by(FxAccount.last_cycle_at.asc().nullsfirst())))
        board = await prices(session, stream_only=True)
        observed_at = datetime.now(timezone.utc)
        history = await minute_history(session, board, observed_at)
    for owner in owners:
        try:
            async with factory() as session:
                await cycle_account(session, owner, board, history, observed_at=observed_at)
        except Exception:
            logger.exception("fx_account_cycle_failed")


async def _pass():
    async with engine.connect() as connection:
        factory = async_sessionmaker(connection, autoflush=False, expire_on_commit=False)
        await run_once(factory)


def _consume_result(task):
    if not task.cancelled():
        task.exception()


async def supervised_pass(timeout=50):
    # A driver can propagate CancelledError on disconnect or hang during
    # cancellation. Keep the scheduler independent of the connection task.
    task = asyncio.create_task(_pass())
    try:
        done, _ = await asyncio.wait({task}, timeout=timeout)
        if not done:
            raise TimeoutError("FX database pass timed out")
        if task.cancelled():
            raise RuntimeError("FX database pass cancelled unexpectedly")
        task.result()
    finally:
        if not task.done():
            task.add_done_callback(_consume_result)
            task.cancel()


async def run_forever():
    """A failed pass must never stop the next check of open positions."""
    while True:
        try:
            await supervised_pass()
        except Exception:
            logger.exception("fx_cycle_failed")
        await asyncio.sleep(10)
