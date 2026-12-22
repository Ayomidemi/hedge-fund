"""Run the live allocation rule, day by day, with the fund's real constraints.

Uses `app.services.strategy.core.allocate`, trades at the next open with 10 bps
slippage and 5 bps fees, never resizes a holding that stays selected, and leaves
the cash reserve earning nothing. Dividends arrive through adjusted prices.

    PYTHONPATH=backend backend/.venv/bin/python scripts/research/core_rule_backtest.py /tmp/hf_long
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from app.services.strategy.core import CORE_ETFS, STRATEGY_TICKERS, allocate, exit_reason

SLIP, FEE = 0.0010, 0.0005


def run(px, op, core_pct, bills_pct, start="2008-07-01", halt=None):
    dates = px.index
    hist = {t: [(d.date(), v) for d, v in px[t].items() if v == v] for t in CORE_ETFS}
    size = {}
    cash, held, curve, trades, target, month, halted = 1.0, {}, [], 0, None, None, None
    peak = 1.0
    for n, day in enumerate(dates):
        if day < pd.Timestamp(start):
            continue
        if (day.year, day.month) != month and halted is None:
            month = (day.year, day.month)
            window = {t: rows[max(0, n - 330):n] for t, rows in hist.items()} if all(len(r) == len(dates) for r in hist.values()) else {t: [x for x in rows if x[0] < day.date()][-330:] for t, rows in hist.items()}
            target = allocate(window, day.date(), core_pct=core_pct, bills_pct=bills_pct) or target
        equity = cash + sum(q * op[t].iloc[n] for t, q in held.items())
        want = target.weights if target and halted is None else {}
        for t in [t for t in held if not want or exit_reason(t, size[t], target)]:
            cash += held.pop(t) * op[t].iloc[n] * (1 - SLIP) * (1 - FEE)
            trades += 1
        for t, w in want.items():
            if t not in held and op[t].iloc[n] == op[t].iloc[n]:
                spend = min(equity * w / 100, cash)
                held[t] = spend / (op[t].iloc[n] * (1 + SLIP) * (1 + FEE))
                cash -= spend
                size[t] = w
                trades += 1
        value = cash + sum(q * px[t].iloc[n] for t, q in held.items())
        peak = max(peak, value)
        if halt and halted is None and 1 - value / peak >= halt / 100:
            halted = day
        curve.append((day, value))
    s = pd.Series(dict(curve))
    return s, trades, halted


def main():
    folder = Path(sys.argv[1])
    raw = {t: pd.read_csv(folder / f"{t}.csv", parse_dates=["date"]).drop_duplicates("date").set_index("date") for t in STRATEGY_TICKERS}
    index = raw["SPY"].index
    px = pd.DataFrame({t: f["adjClose"].reindex(index) for t, f in raw.items()})
    op = pd.DataFrame({t: f["adjOpen"].reindex(index) for t, f in raw.items()})
    print("core% bills% | CAGR  sharpe  maxDD  worst yr | 2008H2-12  2013-19  2020-26 | last 3y | trades/yr | halt")
    for core, bills, halt, label in ((22.5, 56, 5, "medium profile"), (36, 42, 8, "high profile"), (60, 20, 0, "60% core"), (80, 0, 0, "80% core"), (99, 0, 0, "fully invested")):
        s, trades, halted = run(px, op, core, bills, halt=halt)
        r = s.pct_change().dropna()
        c = lambda x: 100 * ((1 + x).prod() ** (252 / len(x)) - 1)
        yearly = (1 + r).groupby(r.index.year).prod() - 1
        print(f"{core:4.1f} {bills:5.0f}   | {c(r):5.2f} {r.mean() / r.std() * 252 ** .5:6.2f} {100 * (1 - s / s.cummax()).max():6.1f} {100 * yearly.min():6.1f} ({yearly.idxmin()})"
              f" | {c(r[:'2012']):6.2f} {c(r['2013':'2019']):9.2f} {c(r['2020':]):8.2f} | {c(r.iloc[-756:]):6.2f} | {trades / (len(r) / 252):5.1f} | {halted or 'never'}  {label}")
    spy = px["SPY"]["2008-07-01":].pct_change().dropna()
    print("SPY held: CAGR %.2f, max drawdown %.1f" % (100 * ((1 + spy).prod() ** (252 / len(spy)) - 1), 100 * (1 - (1 + spy).cumprod() / (1 + spy).cumprod().cummax()).max()))
    now = allocate({t: [(d.date(), v) for d, v in px[t].dropna().items()] for t in CORE_ETFS}, pd.Timestamp("2026-12-22").date(), core_pct=40, bills_pct=40)
    print("decision for 2026-12-22, made on", now.decided_on, {k: round(v, 1) for k, v in now.weights.items()})
    for t, e in now.evidence.items():
        print("  ", t, {k: round(v, 3) if isinstance(v, float) else v for k, v in e.items()})


if __name__ == "__main__":
    main()
