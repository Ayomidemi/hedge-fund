"""Connect the pure allocation rule to stored prices, orders and both ledgers."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from time import monotonic
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.models import CashLedgerEntry, Instrument, InstrumentQuote, MarketPriceBar, RetailTransaction
from app.services.paper_fund.calendar import NEW_YORK, session_bounds
from app.services.strategy.core import CORE_ETFS, STRATEGY_TICKERS, Allocation, allocate, exit_reason, is_strategy_order

ZERO = Decimal("0")
CENT = Decimal("0.01")
DIVIDEND_LOOKBACK_DAYS = 10

INSTRUMENTS = {
    "SPY": ("SPDR S&P 500 ETF Trust", "US Large Cap Equity"),
    "QQQ": ("Invesco QQQ Trust", "US Growth Equity"),
    "EFA": ("iShares MSCI EAFE ETF", "International Equity"),
    "IEF": ("iShares 7-10 Year Treasury Bond ETF", "Treasury Bonds"),
    "GLD": ("SPDR Gold Shares", "Gold"),
    "BIL": ("SPDR Bloomberg 1-3 Month T-Bill ETF", "Treasury Bills"),
}


async def ensure_instruments(session) -> None:
    """Create the six fixed ETF records, and keep their class and grouping right."""
    statement = insert(Instrument).values([
        dict(id=uuid4(), ticker=ticker, name=name, asset_class="etf", exchange="US", currency="USD", sector=sector)
        for ticker, (name, sector) in INSTRUMENTS.items()
    ])
    await session.execute(statement.on_conflict_do_update(
        index_elements=["ticker"],
        set_={"asset_class": "etf", "sector": statement.excluded.sector},
        where=(Instrument.asset_class != "etf") | (func.coalesce(Instrument.sector, "") != statement.excluded.sector),
    ))


# Completed daily bars are fixed during a session, and both engines need them
# every 30 seconds. Reloading them each time costs ~300 MB of database traffic a day.
HISTORY_CACHE_SECONDS = 900
_history_cache: dict = {}


async def load_histories(session, tickers, as_of) -> dict:
    from types import SimpleNamespace
    from app.services.risk.risk_centre import _load_price_histories
    key = (as_of, frozenset(tickers))
    cached = _history_cache.get(key)
    if cached and monotonic() - cached[0] < HISTORY_CACHE_SECONDS:
        return cached[1]
    histories = await _load_price_histories(session, [SimpleNamespace(ticker=t) for t in key[1]], as_of=as_of)
    if all(histories.get(ticker) for ticker in key[1]):
        _history_cache.clear()
        _history_cache[key] = (monotonic(), histories)
    return histories


async def stale_strategy_quotes(session, now: datetime) -> dict[str, set]:
    """Rule ETFs whose stored quote is missing or about to be too old to trade on."""
    from app.services.market_radar.execution import quote_rejection
    rows = await session.execute(select(Instrument, InstrumentQuote)
        .outerjoin(InstrumentQuote, InstrumentQuote.instrument_id == Instrument.id)
        .where(Instrument.ticker.in_(STRATEGY_TICKERS)))
    return {instrument.ticker: {instrument.id} for instrument, quote in rows
            if quote_rejection(quote, now) or (now - quote.as_of).total_seconds() >= 60}


def allocation_from_bars(histories: dict, now: datetime, policy: dict) -> Allocation | None:
    closes = {ticker: [(bar.bar_date, float(bar.adjusted_close_price or 0)) for bar in histories.get(ticker, [])]
              for ticker in CORE_ETFS}
    return allocate(closes, now.astimezone(NEW_YORK).date(), core_pct=float(policy["core_pct"]), bills_pct=float(policy["bills_pct"]))


def strategy_exits(allocation: Allocation, orders) -> dict:
    """Order id to reason, for open strategy holdings this month's decision drops."""
    exits = {}
    for order in orders:
        if order.status == "open" and is_strategy_order(order):
            reason = exit_reason(order.ticker, float(order.evidence.get("target_weight_pct") or 0), allocation)
            if reason:
                exits[order.id] = reason
    return exits


async def _dividends_due(session, orders, now: datetime) -> list[tuple]:
    """(order, ex-date, per-share cash) for shares held through an ex-date open."""
    since = (now - timedelta(days=DIVIDEND_LOOKBACK_DAYS)).date()
    held = [o for o in orders if o.opened_at is not None and is_strategy_order(o)
            and (o.status == "open" or (o.closed_at is not None and o.closed_at.date() >= since))]
    if not held:
        return []
    rows = await session.execute(select(MarketPriceBar.instrument_id, MarketPriceBar.bar_date, MarketPriceBar.raw_payload["divCash"].label("cash"))
        .where(MarketPriceBar.instrument_id.in_({o.instrument_id for o in held}), MarketPriceBar.source == "tiingo",
               MarketPriceBar.bar_date >= since))
    due = []
    for instrument_id, day, cash in rows:
        amount = Decimal(str(cash or 0))
        bounds = session_bounds(datetime(day.year, day.month, day.day, 12, tzinfo=NEW_YORK))
        if amount <= 0 or bounds is None:
            continue
        for order in held:
            if (order.instrument_id == instrument_id and order.opened_at < bounds[0]
                    and (order.closed_at is None or order.closed_at >= bounds[0])):
                due.append((order, day, amount))
    return due


async def book_capital_dividends(session, portfolio, orders, now: datetime) -> Decimal:
    total = ZERO
    for order, day, per_share in await _dividends_due(session, orders, now):
        amount = (per_share * order.quantity).quantize(CENT)
        added = await session.scalar(insert(CashLedgerEntry).values(
            id=uuid4(), portfolio_id=portfolio.id, entry_date=now.date(), amount=amount, currency="USD", entry_type="dividend",
            platform="automatic_paper", description=f"{order.ticker} dividend, ex-date {day}: ${per_share} on {order.quantity} shares.",
            idempotency_key=f"dividend:{order.id}:{day.isoformat()}",
        ).on_conflict_do_nothing().returning(CashLedgerEntry.id))
        total += amount if added else ZERO
    return total


async def book_invest_dividends(session, account, plans, now: datetime) -> Decimal:
    """Credit the Invest account. The caller holds its lock and commits."""
    total = ZERO
    for plan, day, per_share in await _dividends_due(session, plans, now):
        amount = (per_share * plan.quantity).quantize(CENT)
        added = await session.scalar(insert(RetailTransaction).values(
            id=uuid4(), account_id=account.id, entry_type="DIVIDEND", amount=amount, currency=account.base_currency,
            instrument_id=plan.instrument_id, occurred_at=now.astimezone(timezone.utc), source="paper",
            description=f"{plan.ticker} dividend, ex-date {day}: ${per_share} on {plan.quantity} shares.",
            idempotency_key=f"dividend:{plan.id}:{day.isoformat()}",
        ).on_conflict_do_nothing().returning(RetailTransaction.id))
        if added:
            account.cash_balance += amount
            total += amount
    return total
