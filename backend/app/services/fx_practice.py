"""Forward observation only. Never creates, settles or reserves an FX order."""
from collections import Counter, defaultdict
from statistics import median
from copy import deepcopy
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal as D

from sqlalchemy import func, select, text

from app.core.fx_pairs import PAIRS
from app.models.fx import FxAccount, FxDailyMark, FxMinute, FxPracticeSession, FxTrade
from app.services.fx import POLICY
from app.services.fx_automation import NY, current
from app.services.fx_quotes import Quote, prices
from app.services.portfolio.calculations import money

MINUTE = timedelta(minutes=1)
HOUR = timedelta(hours=1)


def entry_time(day):
    return datetime.combine(day, time(9, 1), NY).astimezone(timezone.utc)


def candidates(history, start):
    """Require 60 exact NY minute keys, excluding the 09:00 buffer minute."""
    result = {}
    for pair in PAIRS:
        try:
            ticks = [D(history[start + i * MINUTE][pair]) for i in range(60)]
            if any(not p.is_finite() or p <= 0 for p in ticks):
                raise ValueError
        except (ArithmeticError, ValueError, KeyError, TypeError):
            result[pair] = {"reason": "Missing minutes"}
            continue
        low, high, last = min(ticks[:30]), max(ticks[:30]), ticks[-1]
        row = result[pair] = dict(low=str(low), high=str(high), last=str(last))
        if low <= last <= high:
            row["reason"] = "Inside range"
        else:
            distance = max(last - high, low - last)
            row.update(side="long" if last > high else "short",
                       score=str(distance / max(high - low, D("1e-12"))))
    ranked = sorted((p for p in result if "score" in result[p]),
                    key=lambda p: (-D(result[p]["score"]), p))
    for rank, pair in enumerate(ranked, 1):
        result[pair]["rank"] = rank
    return result


def usable(q, now, boundary):
    return (current(q, now) and q.as_of >= boundary and 0 < q.bid < q.ask
            and 0 < q.usd_bid <= q.usd_ask
            and (q.pair.endswith("USD") or q.conversion_at is not None))


def snapshot(q):
    return dict(q.model_dump(mode="json"),
                spread_bp=str(round((q.ask-q.bid)*20000/(q.ask+q.bid), 4)))


def daily_halt(account, mark, realized_today, now):
    # Mirror the automatic account's UTC loss floor, including its latched halt.
    day = now.astimezone(timezone.utc).date().isoformat()
    loss_limit = account.starting_cash * D(str(POLICY["daily_loss_pct"])) / 100
    return (account.diagnostics.get("halted_day") == day or
            mark.equity <= mark.balance - realized_today - loss_limit)


def select_basket(rows, equity, halted=False):
    exposure = Counter()
    count = 0
    for pair, row in sorted(rows.items(), key=lambda item: item[1].get("rank", 99)):
        if "entry" not in row:
            row.setdefault("reason", "No fresh quote")
            row["missing_quote"] = True
        if "reason" in row:
            continue
        q = Quote(**row["entry"])
        if halted:
            row["reason"] = "Daily loss limit"
        elif (q.ask - q.bid) * 10000 > q.bid * 3:
            row["reason"] = "Spread over 3 bp"
        elif count >= 3:
            row["reason"] = "Position limit"
        elif max(exposure[pair[:3]], exposure[pair[3:]]) >= 2:
            row["reason"] = "Currency limit"
        else:
            cost = D(1) if pair.startswith("USD") else q.ask * q.usd_ask
            units = min(1_000_000, int(equity * D("0.1995") / cost))
            if units <= 0 or units * cost < equity / 100:
                row["reason"] = "Below minimum size"
                continue
            row["units"] = units
            exposure.update([pair[:3], pair[3:]])
            count += 1


def outcome(row, exit_quote, stress=False, delayed=False):
    entry = Quote(**row["delay" if delayed else "entry"])
    long = row["side"] == "long"
    opening = entry.ask if long else entry.bid
    closing = exit_quote.bid if long else exit_quote.ask
    change = closing - opening if long else opening - closing
    if stress:
        change -= (entry.ask - entry.bid + exit_quote.ask - exit_quote.bid) / 2
    bid, ask = exit_quote.usd_bid, exit_quote.usd_ask
    if entry.pair.startswith("USD"):
        # Widen the original quote before inversion. Inverse rates are nonlinear.
        half = (exit_quote.ask - exit_quote.bid) / 2 if stress else D(0)
        bid, ask = 1 / (exit_quote.ask + half), 1 / (exit_quote.bid - half)
    elif stress:
        half = (ask - bid) / 2
        bid, ask = bid - half, ask + half
    return money(change * row["units"] * (bid if change >= 0 else ask))


def advance(journal, day, now, board, valuation):
    """One basket per day. Freeze first observed quotes before applying rank limits."""
    start = entry_time(day)
    end = start + HOUR
    rows = journal["pairs"]
    if now < start:
        return False
    if now < start + MINUTE:
        for pair, row in rows.items():
            q = board.get(pair)
            if "entry" not in row and usable(q, now, start):
                row["entry"] = snapshot(q)
        return False
    if not journal.get("ranked"):
        select_basket(rows, D(journal["opening"]), journal.get("halted", False))
        journal["ranked"] = True
    for pair, row in rows.items():
        if "units" not in row or "exit" in row:
            continue
        q = board.get(pair)
        if now < end:
            initial = Quote(**row["entry"])
            if not usable(q, now, initial.as_of):
                continue
            if initial.as_of + MINUTE <= q.as_of < initial.as_of + 2 * MINUTE:
                row.setdefault("delay", snapshot(q))
            if q.as_of <= initial.as_of + 5 * MINUTE:
                ratio = (q.ask if row["side"] == "long" else q.bid) / ((initial.ask + initial.bid) / 2)
                if (ratio <= D("0.9999") if row["side"] == "long" else ratio >= D("1.0001")):
                    row["touch_at"] = row.get("touch_at", q.as_of.isoformat())
        elif usable(q, now, end):
            row.update(exit=snapshot(q), pnl=str(outcome(row, q)),
                       stressed=str(outcome(row, q, stress=True)), late=now >= end + MINUTE)
            if "delay" in row:
                row["delayed_pnl"] = str(outcome(row, q, delayed=True))
    if now < end:
        return False
    if valuation and "closing" not in journal:
        journal.update(closing=str(valuation.equity), close_at=valuation.as_of.isoformat())
    if any("units" in r and "exit" not in r for r in rows.values()):
        return False
    return "closing" in journal or now >= end + MINUTE


async def observe(factory, *, at=None):
    """Serialize observers in their own transaction, after the watchdog commits."""
    async with factory() as s:
        if not await s.scalar(text("SELECT pg_try_advisory_xact_lock(4100010, 901)")):
            return
        now = at or datetime.now(timezone.utc)
        day = now.astimezone(NY).date()
        start = entry_time(day)
        opening = day.weekday() < 5 and start <= now < start + MINUTE
        active = list(await s.scalars(select(FxPracticeSession).where(
            FxPracticeSession.finished.is_(False))))
        if not opening and not active:
            return
        board = await prices(s, stream_only=True)
        now = at or datetime.now(timezone.utc)
        marks = {v.owner_id: v for v in await s.scalars(select(FxDailyMark).where(
            FxDailyMark.as_of.between(now - timedelta(seconds=30), now)))}
        if opening and now < start + MINUTE:
            first = start - HOUR - MINUTE
            history = {m.minute: m.prices for m in await s.scalars(select(FxMinute).where(
                FxMinute.minute >= first, FxMinute.minute < first + HOUR))}
            busy = {item.owner_id for item in active}
            midnight = start.replace(hour=0, minute=0)
            realized = dict((await s.execute(select(FxTrade.owner_id, func.sum(FxTrade.realized_usd))
                .where(FxTrade.closed_at >= midnight, FxTrade.closed_at <= now)
                .group_by(FxTrade.owner_id))).all())
            for account in await s.scalars(select(FxAccount).where(FxAccount.trading_mode == "automatic")):
                mark = marks.get(account.owner_id)
                if account.owner_id in busy or not mark or mark.as_of < start or mark.equity <= 0:
                    continue
                record = FxPracticeSession(owner_id=account.owner_id, day=day, finished=False,
                    journal=dict(opening=str(mark.equity), open_at=mark.as_of.isoformat(),
                                 halted=daily_halt(account, mark, realized.get(account.owner_id, 0), now),
                                 positions=mark.marks, pairs=candidates(history, first)))
                s.add(record)
                active.append(record)
        for record in active:
            state = deepcopy(record.journal)
            previous = state.get("sample_at")
            if previous and now - datetime.fromisoformat(previous) > MINUTE:
                state["sampling_gap"] = True
            if now < entry_time(record.day) + HOUR:
                state["sample_at"] = now.isoformat()
                if not any(current(q, now) for q in board.values()):
                    state["feed_gap"] = True
            mark = marks.get(record.owner_id)
            end = entry_time(record.day) + HOUR
            if not mark or not end <= mark.as_of < end + MINUTE:
                mark = None
            record.finished = advance(state, record.day, now, board, mark)
            if state != record.journal:
                record.journal = state
        await s.commit()



def summary(sessions):
    keys = ("account", "shadow", "stress")
    return {key: str(sum(D(s[key]) for s in sessions)) if sessions else None for key in keys}


def drawdown(sessions, key):
    level = peak = worst = D("0.00")
    for row in sorted(sessions, key=lambda s: s["day"]):
        level += D(row[key])
        peak = max(level, peak)
        worst = max(worst, peak - level)
    return str(worst) if sessions else None


def report(records, now):
    """Show unmatched sessions, never silently turn missing exits into zeroes."""
    sessions = []
    for record in records:
        j = record.journal
        pairs = j["pairs"]
        trades = [row for row in pairs.values() if "units" in row]
        issues = []
        if j.get("halted"):
            issues.append("Daily loss limit")
        if j.get("sampling_gap"):
            issues.append("Sampling gap")
        if j.get("feed_gap"):
            issues.append("Feed outage")
        due = entry_time(record.day) + HOUR
        covered = sum("entry" in r and r.get("reason") != "Missing minutes" for r in pairs.values())
        if j.get("ranked") and covered < len(pairs):
            issues.append("Partial coverage" if covered else "No usable data")
        if any(r.get("late") for r in trades):
            issues.append("Late exit")
        if now >= due + MINUTE:
            if any("exit" not in r for r in trades):
                issues.append("Exit overdue")
            if "closing" not in j:
                issues.append("Account mark missing")
        closed = record.finished and all("exit" in r for r in trades)
        spreads = sorted(D(r["entry"]["spread_bp"]) for r in trades if r["entry"].get("spread_bp"))
        sessions.append(dict(
            day=record.day, count=len(trades), issues=issues, finished=closed,
            covered=covered, touches=sum("touch_at" in r for r in trades),
            spread=str(median(spreads)) if spreads else None,
            delayed=str(sum(D(r["delayed_pnl"]) for r in trades))
            if closed and trades and all("delayed_pnl" in r for r in trades) else None,
            account=str(D(j["closing"]) - D(j["opening"])) if "closing" in j else None,
            shadow=str(sum((D(r["pnl"]) for r in trades), D("0.00"))) if closed and covered else None,
            stress=str(sum((D(r["stressed"]) for r in trades), D("0.00"))) if closed and covered else None,
        ))
    priced = [s for s in sessions if s["shadow"] is not None]
    matched = [s for s in priced if s["account"] is not None and not s["issues"]]
    weeks = defaultdict(list)
    for row in matched:
        weeks[row["day"] - timedelta(days=row["day"].weekday())].append(row)
    profits = sorted(D(s["shadow"]) for s in matched)
    days = {s["day"] for s in sessions}
    missed = []
    if days:
        day = min(days)
        while entry_time(day) + MINUTE <= now:
            if day.weekday() < 5 and day not in days:
                missed.append(day)
            day += timedelta(days=1)
    return dict(sessions=sessions, matched=len(matched), totals=summary(matched), missed=missed,
                all_priced=str(sum(D(s["shadow"]) for s in priced)) if priced else None,
                without_best_three=str(sum(profits[:-3])) if len(profits) > 3 else None,
                drawdown={k: drawdown(matched, k) for k in ("account", "shadow")},
                weeks=[dict(monday=day, count=len(group), **summary(group))
                       for day, group in sorted(weeks.items(), reverse=True)],
                latest=records[0].journal if records else None)


async def coverage(session, now):
    """Read only completed minutes. A partial current minute must not mask a gap."""
    day = now.astimezone(NY).date()
    while day.weekday() >= 5:
        day += timedelta(days=1)
    start = entry_time(day) - HOUR - MINUTE
    cutoff = min(start + HOUR, now.replace(second=0, microsecond=0))
    expected = max(0, (cutoff - start) // MINUTE)
    marks = {}
    if expected:
        marks = {m.minute: m.prices for m in await session.scalars(select(FxMinute).where(
            FxMinute.minute >= start, FxMinute.minute < cutoff))}
    complete = sum(all(pair in (marks.get(start + i * MINUTE) or {}) for i in range(expected))
                   for pair in PAIRS) if expected else 0
    return dict(day=day, minutes=len(marks), expected=expected, complete=complete)


async def overview(session, owner):
    now = datetime.now(timezone.utc)
    since = now.astimezone(NY).date() - timedelta(days=83)
    rows = list(await session.scalars(select(FxPracticeSession).where(
        FxPracticeSession.owner_id == owner, FxPracticeSession.day >= since
    ).order_by(FxPracticeSession.day.desc())))
    return dict(report(rows, now), coverage=await coverage(session, now))

