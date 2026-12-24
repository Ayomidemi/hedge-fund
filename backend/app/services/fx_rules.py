"""Rules shared by the live paper engine and historical comparison."""
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal as D


@dataclass(frozen=True)
class Rules:
    trend: bool = False
    shared: bool = False
    failed_exit: bool = False


PROFILES = {
    "baseline": Rules(),
    "trend": Rules(trend=True),
    "shared": Rules(shared=True),
    "filtered": Rules(trend=True, shared=True),
    "failed": Rules(failed_exit=True),
    "combined": Rules(True, True, True),
}


def legs(pair, side):
    base, counter = pair[:3], pair[3:]
    return (base, counter) if side == "long" else (counter, base)


def trend_confirmed(history, pair, side):
    # The two 15-minute means precede the entire breakout window.
    if len(history) < 60:
        return False
    try:
        prior = [D(row[pair]) for row in history[-60:-15]]
        if not all(x.is_finite() and x > 0 for x in prior):
            return False
        delta = sum(prior[-15:]) - sum(prior[:15])
    except (KeyError, ValueError, ArithmeticError, TypeError):
        return False
    return delta > 0 if side == "long" else delta < 0


def boundary(history, pair, side):
    prices = [D(row[pair]) for row in history[-15:-2]]
    return max(prices) if side == "long" else min(prices)


def failed_breakout(trade, history, now):
    # Wait for two fully completed post-entry minutes. Never apply retroactively.
    level = (getattr(trade, "signal", None) or {}).get("failure_level")
    if not level or len(history) < 2:
        return False
    if now.replace(second=0, microsecond=0) - timedelta(minutes=2) < trade.opened_at:
        return False
    try:
        line = D(level)
        marks = [D(row[trade.pair]) for row in history[-2:]]
        if not all(x.is_finite() and x > 0 for x in [line, *marks]):
            return False
        return max(marks) <= line if trade.side == "long" else min(marks) >= line
    except (KeyError, TypeError, ArithmeticError, ValueError):
        return False


def allocation(equity, gross, currencies, directional, pair, side, shared, policy):
    base, counter = pair[:3], pair[3:]
    pair_limit = equity * policy["max_pair_pct"] / 100
    available = min(pair_limit, equity * policy["max_gross_pct"] / 100 - gross,
                    equity * policy["max_currency_pct"] / 100 - max(currencies[base], currencies[counter]))
    if shared:
        bought, sold = legs(pair, side)
        available = min(available, pair_limit - max(directional[bought, 1], directional[sold, -1]))
    return available - equity * D("0.0005")

