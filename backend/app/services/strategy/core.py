"""Monthly ETF allocation shared by the Capital and Invest accounts.

Once a month, from completed adjusted daily closes, hold the strongest three of
five broad ETFs, and only those above their 200-day average. Treasury bills earn
interest on empty slots and on money the risk limits keep out of the market.
Bills are resized only when a refilled slot needs the cash, because trading them
costs about a month of their interest.

Everything here is pure, so `scripts/research/core_rule_backtest.py` runs the
same decisions the workers do.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from math import isfinite
from uuid import NAMESPACE_URL, UUID, uuid5

CORE_ETFS = ("SPY", "QQQ", "EFA", "IEF", "GLD")
BILLS_ETF = "BIL"
STRATEGY_TICKERS = (*CORE_ETFS, BILLS_ETF)
SLOTS = 3
TREND_SESSIONS = 200
MOMENTUM_SESSIONS = (63, 126, 252)
MIN_CLOSES = 253

# Entries may pay up to 0.3% above the quote that created the order. There is no
# price target; the stop is a last resort far below the monthly trend exit.
LIMIT_BUFFER_BPS = 30
CATASTROPHE_STOP_PCT = 25
NO_TARGET_MULTIPLE = 10
BILLS_TOLERANCE_PCT = 1


@dataclass(frozen=True)
class Allocation:
    """`weights` are percentages of equity by ticker, for one decision date."""

    decided_on: date
    weights: dict[str, float]
    evidence: dict[str, dict]


def decision_date(sessions: list[date], today: date) -> date | None:
    """The last completed session of the month before `today`."""
    earlier = [day for day in sessions if (day.year, day.month) < (today.year, today.month)]
    return max(earlier) if earlier else None


def score(closes: list[float]) -> dict | None:
    """Trend and momentum from completed adjusted closes, oldest first."""
    if len(closes) < MIN_CLOSES or any(not isfinite(value) or value <= 0 for value in closes[-MIN_CLOSES:]):
        return None
    last = closes[-1]
    average = sum(closes[-TREND_SESSIONS:]) / TREND_SESSIONS
    momentum = sum(last / closes[-1 - span] - 1 for span in MOMENTUM_SESSIONS) / len(MOMENTUM_SESSIONS)
    return {"close": last, "average_200d": average, "momentum": momentum, "above_trend": last > average}


def allocate(histories: dict[str, list[tuple[date, float]]], today: date, *, core_pct: float, bills_pct: float) -> Allocation | None:
    """Return this month's holdings, or None when any core history is unusable.

    Missing data must never read as a sell signal, so one incomplete ETF blocks
    the whole decision and leaves the current holdings alone.
    """
    sessions = [day for day, _ in histories.get("SPY", [])]
    decided_on = decision_date(sessions, today)
    if decided_on is None:
        return None
    evidence = {}
    for ticker in CORE_ETFS:
        rows = sorted((day, close) for day, close in histories.get(ticker, []) if day <= decided_on)
        if not rows or rows[-1][0] != decided_on:
            return None
        measured = score([close for _, close in rows])
        if measured is None:
            return None
        evidence[ticker] = measured
    qualified = sorted((t for t in CORE_ETFS if evidence[t]["above_trend"]),
                       key=lambda t: (-evidence[t]["momentum"], t))
    weights = {ticker: core_pct / SLOTS for ticker in qualified[:SLOTS]}
    bills = bills_pct + core_pct * (SLOTS - len(weights)) / SLOTS
    if bills > 0:
        weights[BILLS_ETF] = bills
    return Allocation(decided_on, weights, evidence)


def exit_reason(ticker: str, held_weight: float, allocation: Allocation) -> str | None:
    """Why a held strategy position should be sold, or None to keep it unchanged."""
    if ticker not in allocation.weights:
        return "monthly_trend_exit"
    if ticker == BILLS_ETF and held_weight > allocation.weights[ticker] + BILLS_TOLERANCE_PCT:
        return "bills_resized_for_core"
    return None


def signal_id(ticker: str, decided_on: date, day: date) -> UUID:
    """One attempt per ticker per trading day, stable across workers and restarts."""
    return uuid5(NAMESPACE_URL, f"core-allocation:{ticker}:{decided_on.isoformat()}:{day.isoformat()}")


def split_suspected(order, price) -> bool:
    """A 40% gap between marks of a broad ETF means a share split, not a crash.

    US circuit breakers stop trading at 20% in a day. Selling on such a price
    would book a false loss, so the holding waits for a person instead.
    """
    mark = getattr(order, "mark_price", None)
    return bool(is_strategy_order(order) and mark and price and not mark * 6 / 10 < price < mark * 2)


def is_strategy_order(order) -> bool:
    return (getattr(order, "evidence", None) or {}).get("sleeve") in {"core", "bills"}


def is_bills(order) -> bool:
    return (getattr(order, "evidence", None) or {}).get("sleeve") == "bills"
