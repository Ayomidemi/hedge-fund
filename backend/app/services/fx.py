"""Paper FX with USD collateral. No broker calls or cross-product cash flows."""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert

from app.core.config import settings
from app.models import FxAccount, FxDailyMark, FxTrade
from app.services.fx_quotes import PAIRS, Quote, prices
from app.services.portfolio.calculations import money

START = Decimal("10000.00")
ZERO = Decimal("0.00")


POLICY = {
    "strategy": "15-minute breakout", "max_positions": 3,
    "min_pair_pct": 1, "max_gross_pct": 60, "max_pair_pct": 20, "max_currency_pct": 40,
    "risk_pct": 0.25, "daily_loss_pct": 1, "cooldown_minutes": 60,
    "max_spread_bps": 3, "max_hours": 4,
}


class FxError(ValueError):
    pass


class Mode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["manual", "automatic"]


class Execution(BaseModel):
    model_config = ConfigDict(extra="forbid")
    price: Decimal = Field(gt=0, max_digits=20, decimal_places=8)
    source: Literal["daily", "stream"]


class Entry(Execution):
    pair: str = Field(pattern="^(" + "|".join(PAIRS) + ")$")
    side: Literal["long", "short"]
    units: int = Field(strict=True, ge=1, le=1_000_000)
    request_id: UUID


class TradeView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    pair: str
    side: str
    units: int
    entry: Decimal
    origin: str
    stop_price: Decimal | None
    target_price: Decimal | None
    exit_reason: str | None
    signal: dict | None
    entry_source: str
    entry_as_of: datetime
    opened_at: datetime
    exit_price: Decimal | None
    exit_source: str | None
    exit_as_of: datetime | None
    closed_at: datetime | None
    realized_usd: Decimal | None
    mark: Decimal | None = None
    pnl: Decimal | None = None
    exposure: Decimal | None = None


class Desk(BaseModel):
    trading_mode: Literal["manual", "automatic"]
    last_valuation_at: datetime | None
    last_cycle_at: datetime | None
    diagnostics: dict
    policy: dict
    starting_cash: Decimal
    balance: Decimal
    realized: Decimal
    unrealized: Decimal | None
    equity: Decimal | None
    exposure: Decimal | None
    available: Decimal | None
    quotes: list[Quote]
    positions: list[TradeView]
    history: list[TradeView]
    closed_count: int
    generated_at: datetime


def notional(pair, units, price, quote):
    return money(Decimal(units) if pair.startswith("USD") else price * units * quote.usd_ask)


def conversion(trade, quote):
    # Sell quote-currency profits at the bid, or buy losses at the ask.
    # Inverting a USD-base quote also swaps its two sides.
    close = quote.bid if trade.side == "long" else quote.ask
    amount = (close - trade.entry) * trade.units * (1 if trade.side == "long" else -1)
    if trade.pair.startswith("USD"):
        rate = 1 / quote.ask if amount >= 0 else 1 / quote.bid
    else:
        rate = quote.usd_bid if amount >= 0 else quote.usd_ask
    return money(amount * rate), rate


def profit(trade, quote):
    return conversion(trade, quote)[0]


def settle(trade, quote, now, reason):
    trade.exit_price = quote.bid if trade.side == "long" else quote.ask
    trade.exit_source, trade.exit_as_of = quote.source, quote.as_of
    trade.closed_at, trade.exit_reason = now, reason
    trade.realized_usd, trade.exit_usd_rate = conversion(trade, quote)


def mark_position(row, quote, now):
    view = TradeView.model_validate(row)
    if (quote.usable(now) and quote.as_of >= row.entry_as_of
            and (row.entry_source != "stream" or quote.source == "stream")):
        view.mark = quote.bid if row.side == "long" else quote.ask
        view.pnl = profit(row, quote)
        view.exposure = notional(row.pair, row.units, view.mark, quote)
    return view


async def _snapshot(session, account, quotes, now):
    opened, history = [], []
    realized, count = ZERO, 0
    if account:
        owned = FxTrade.owner_id == account.owner_id
        opened = list(await session.scalars(select(FxTrade).where(owned, FxTrade.closed_at.is_(None))
                                            .order_by(FxTrade.opened_at.desc())))
        realized, count = (await session.execute(select(func.coalesce(func.sum(FxTrade.realized_usd), 0),
            func.count()).where(owned, FxTrade.closed_at.is_not(None)))).one()
        if count:
            history = list(await session.scalars(select(FxTrade).where(owned, FxTrade.closed_at.is_not(None))
                                                 .order_by(FxTrade.closed_at.desc(), FxTrade.id).limit(50)))
    positions = [mark_position(row, quotes[row.pair], now) for row in opened]
    start = account.starting_cash if account else START
    balance = money(start + realized)
    unrealized = equity = exposure = available = None
    if all(p.pnl is not None for p in positions):
        unrealized = sum((p.pnl for p in positions), ZERO)
        equity = balance + unrealized
        exposure = sum((p.exposure for p in positions), ZERO)
        available = max(ZERO, equity - exposure)
    valuation = await session.scalar(select(func.max(FxDailyMark.as_of)).where(
        FxDailyMark.owner_id == account.owner_id)) if account else None
    return Desk(policy={**POLICY, "profile": settings.hf_fx_strategy}, last_valuation_at=valuation,
                trading_mode=account.trading_mode if account else "manual",
                last_cycle_at=account.last_cycle_at if account else None,
                diagnostics=account.diagnostics if account else {},
                starting_cash=start, balance=balance, realized=realized, unrealized=unrealized,
                equity=equity, exposure=exposure, available=available, quotes=list(quotes.values()),
                positions=positions, history=history, closed_count=count, generated_at=now)


async def overview(session, owner):
    # Polling must see one ledger snapshot without holding a row lock that can
    # delay a protective exit. HTTP reads and post-commit mode reads start here.
    query = select(FxAccount).where(FxAccount.owner_id == owner).execution_options(populate_existing=True)
    if not session.in_transaction():
        await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
    else:
        query = query.with_for_update(read=True)
    quotes = await prices(session)
    account = await session.scalar(query)
    return await _snapshot(session, account, quotes, datetime.now(timezone.utc))


def fill_price(quote, request, buying, now):
    if not quote.usable(now):
        raise FxError("A current price is unavailable. Refresh the desk before trading.")
    price = quote.ask if buying else quote.bid
    if request.source != quote.source or (price > request.price if buying else price < request.price):
        raise FxError("The quote changed. Review the updated price and try again.")
    return price


async def set_mode(session, owner, mode):
    await session.execute(insert(FxAccount).values(owner_id=owner, starting_cash=START).on_conflict_do_nothing())
    account = await session.scalar(select(FxAccount).where(FxAccount.owner_id == owner).with_for_update()
                                   .execution_options(populate_existing=True))
    if account.trading_mode != mode:
        account.trading_mode = mode
        account.diagnostics = {"halted_day": account.diagnostics.get("halted_day")}
        account.last_cycle_at = None
    await session.commit()
    return await overview(session, owner)


async def execute(session, owner, request, trade_id=None):
    quotes = await prices(session)
    # Serialize all cash commitments per owner. Fetch external data before locking.
    if trade_id is None:
        await session.execute(insert(FxAccount).values(owner_id=owner, starting_cash=START).on_conflict_do_nothing())
    account = await session.scalar(select(FxAccount).where(FxAccount.owner_id == owner).with_for_update()
                                   .execution_options(populate_existing=True))
    now = datetime.now(timezone.utc)
    if trade_id is None:
        existing = await session.scalar(select(FxTrade).where(
            FxTrade.owner_id == owner, FxTrade.request_id == request.request_id))
        if existing:
            if (existing.pair, existing.side, existing.units) != (request.pair, request.side, request.units):
                raise FxError("This request was already used for another trade.")
        else:
            if account.trading_mode != "manual":
                raise FxError("Switch to Manual before opening a discretionary position.")
            quote = quotes[request.pair]
            before = await _snapshot(session, account, quotes, now)
            now = datetime.now(timezone.utc)
            price = fill_price(quote, request, request.side == "long", now)
            if any(p.pair == request.pair for p in before.positions):
                raise FxError("Close the existing position in this pair first.")
            if before.available is None or any(not quotes[p.pair].usable(now) for p in before.positions):
                raise FxError("All open positions need current prices before another trade can open.")
            trade = FxTrade(owner_id=owner, pair=request.pair, side=request.side, units=request.units,
                            entry=price, entry_source=quote.source, entry_as_of=quote.as_of,
                            request_id=request.request_id, opened_at=now)
            mark = quote.bid if request.side == "long" else quote.ask
            if (notional(request.pair, request.units, price, quote) > before.available or
                    notional(request.pair, request.units, mark, quote) > before.available + profit(trade, quote)):
                raise FxError("This trade exceeds the available USD equity after the spread.")
            session.add(trade)
    else:
        trade = await session.scalar(select(FxTrade).where(FxTrade.id == trade_id, FxTrade.owner_id == owner))
        if trade is None:
            raise FxError("Position not found in this FX account.")
        if trade.closed_at is None:
            quote = quotes[trade.pair]
            now = datetime.now(timezone.utc)
            fill_price(quote, request, trade.side == "short", now)
            if trade.entry_source == "stream" and quote.source != "stream":
                raise FxError("A position opened on Tiingo requires a current Tiingo price to close.")
            if quote.as_of < trade.entry_as_of:
                raise FxError("The available quote predates this position.")
            settle(trade, quote, now, "manual")
    await session.flush()
    result = await _snapshot(session, account, quotes, datetime.now(timezone.utc))
    await session.commit()
    return result
