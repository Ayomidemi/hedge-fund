"""Long-history comparison of ETF core allocations, 2006 to 2026.

Weights are decided on a completed close and traded at the next close. Each unit
of turnover costs 15 bps (10 slippage, 5 fee), as in paper execution. Cash earns
the BIL return once BIL exists, otherwise zero.

    backend/.venv/bin/python scripts/research/core_allocation_backtest.py /tmp/hf_long
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

COST = 0.0015


def main():
    folder = Path(sys.argv[1])
    names = "SPY QQQ IWM EFA EEM TLT IEF GLD DBC VNQ LQD BIL".split()
    px = pd.DataFrame({n: pd.read_csv(folder / f"{n}.csv", parse_dates=["date"]).drop_duplicates("date").set_index("date")["adjClose"] for n in names})
    px = px[px["SPY"].notna()]
    ret = px.pct_change(fill_method=None).fillna(0)
    sma = px.rolling(200).mean()
    up = (px > sma)
    vol = ret.rolling(63).std() * 252 ** .5
    mom = sum(px / px.shift(k) - 1 for k in (63, 126, 252)) / 3
    month_end = pd.Series(px.index.to_period("M"), index=px.index)
    rebalance = month_end != month_end.shift(-1)

    def run(target, monthly=True, scale=1.0):
        w = (target * scale).astype(float)
        if monthly:
            w = w.where(rebalance, np.nan).ffill()
        w = w.fillna(0)
        held = w.shift(2).fillna(0)                     # decided at t, traded at t+1, earns from t+2
        cash = 1 - held.sum(axis=1)
        r = (held * ret[held.columns]).sum(axis=1) + cash * ret["BIL"] - held.diff().abs().sum(axis=1).fillna(0) * COST
        return r, held.sum(axis=1)

    def one(name, gate=None):
        w = pd.DataFrame({name: 1.0}, index=px.index)
        return w.where(up[[name]], 0) if gate else w

    def trend(assets, cap=1.0, risk_parity=False):
        base = (1 / vol[assets]).div((1 / vol[assets]).sum(axis=1), axis=0) if risk_parity else pd.DataFrame(1 / len(assets), index=px.index, columns=assets)
        return base.where(up[assets], 0)

    def top(assets, n):
        rank = mom[assets].where(up[assets]).rank(axis=1, ascending=False)
        return (rank <= n).astype(float) / n

    broad = "SPY QQQ IWM EFA EEM IEF TLT GLD DBC VNQ".split()
    small = "SPY QQQ EFA IEF GLD".split()
    voltgt = lambda n, tv: (tv / vol[[n]]).clip(upper=1).where(up[[n]], 0)
    tests = {
        "SPY buy and hold": run(one("SPY")), "50% SPY / 50% bills": run(one("SPY"), scale=.5),
        "SPY above 200d": run(one("SPY", 1)), "SPY above 200d, 10% vol target": run(voltgt("SPY", .10)),
        "QQQ above 200d, 10% vol target": run(voltgt("QQQ", .10)),
        "5 ETFs trend, equal": run(trend(small)), "5 ETFs trend, risk parity": run(trend(small, risk_parity=True)),
        "10 ETFs trend, equal": run(trend(broad)), "10 ETFs, top 3 momentum": run(top(broad, 3)), "10 ETFs, top 4 momentum": run(top(broad, 4)),
        "5 ETFs, top 2 momentum": run(top(small, 2)), "5 ETFs, top 3 momentum": run(top(small, 3)),
    }
    spans = [("2007", "2012"), ("2013", "2019"), ("2020", "2026"), ("2007", "2026")]
    print(f"{'':34s}" + "".join(f" | {a}-{b}: cagr sharpe maxdd" for a, b in spans) + " | invested  worst year")
    for name, (r, used) in tests.items():
        line = f"{name:34s}"
        for a, b in spans:
            x = r[a:b]
            eq = (1 + x).cumprod()
            line += f" | {100 * (eq.iloc[-1] ** (252 / len(x)) - 1):10.1f}% {x.mean() / x.std() * 252 ** .5:6.2f} {100 * (1 - eq / eq.cummax()).max():6.1f}"
        yearly = (1 + r["2007":]).groupby(r["2007":].index.year).prod() - 1
        print(line + f" | {100 * used['2007':].mean():5.0f}% {100 * yearly.min():6.1f}% ({yearly.idxmin()})")
    print("BIL annual return, last 12 months: %.2f%%" % (100 * ((1 + ret["BIL"].iloc[-252:]).prod() - 1)))


if __name__ == "__main__":
    main()
