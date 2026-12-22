"""Long-history test of the stock momentum sleeve, 2010 to 2026.

Names are ranked on the last completed session of each week or month, using only
data available then, and traded at the next open. Delisted names are included
and leave at their last price. A neighbourhood of settings is reported so a
choice can rest on the group, not on its best member.

    backend/.venv/bin/python scripts/research/momentum_backtest.py /tmp/hf_long
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from strategy_backtest import FEE, SLIP, lag, load, roll_mean, roll_std

SPANS = (("2010-06-01", "2014-12-31"), ("2015-01-01", "2019-12-31"), ("2020-01-01", "2022-12-31"), ("2023-01-01", "2026-12-31"), ("2010-06-01", "2026-12-31"))


def prepare(p, min_adv=20e6, max_daily_vol=0.04):
    c = p["c"]
    ret = c / lag(c) - 1
    spy = int(np.where(p["names"] == "SPY")[0][0])
    etf = np.isin(p["names"], "SPY QQQ IWM XLK XLF XLE XLV XLY XLP XLI XLU XLB XLRE XLC BIL SGOV RSP MTUM TLT IEF GLD EFA EEM SHY DBC VNQ LQD".split())
    sma = roll_mean(c, 200)
    vol = roll_std(ret, 63)
    tr = np.fmax(p["h"] - p["l"], np.fmax(abs(p["h"] - lag(c)), abs(p["l"] - lag(c))))
    ok = ~etf & (p["raw"] >= 5) & (roll_mean(p["dv"], 20) >= min_adv) & np.isfinite(ret)
    return dict(ok=ok, up=c > sma, calm=vol < max_daily_vol, vol=vol, bull=c[:, spy] > sma[:, spy], atr=roll_mean(tr, 14),
                m12=lag(c, 21) / lag(c, 252) - 1, m6=lag(c, 21) / lag(c, 126) - 1, spy=spy)


def simulate(p, f, *, freq="W", n=20, enter=0.95, keep=0.85, score="m12", stop=None, regime="buy", gross=0.95, start=SPANS[-1][0], end=SPANS[-1][1]):
    dates = pd.DatetimeIndex(p["dates"])
    period = dates.to_period("W-FRI" if freq == "W" else "M")
    decide = np.r_[period[1:] != period[:-1], False]
    o, l, c = p["o"], p["l"], p["c"]
    s = f["m12"] / np.maximum(f["vol"], .005) if score == "voladj" else (f["m12"] + f["m6"]) / 2 if score == "blend" else f["m12"]
    s = np.where(f["ok"] & np.isfinite(s), s, np.nan)
    cash, pos, curve, trades, turn = 1.0, {}, [], [], 0.0
    idx = np.where((dates >= start) & (dates <= end))[0]
    for t in idx:
        if decide[t - 1]:
            d = t - 1
            rank = pd.Series(s[d]).rank(pct=True).to_numpy()
            good = (rank >= keep) & f["up"][d]
            if regime == "exit" and not f["bull"][d]:
                good[:] = False
            for i in list(pos):
                if not good[i] and np.isfinite(o[t, i]):
                    x = pos.pop(i)
                    px = o[t, i] * (1 - SLIP)
                    cash += x["q"] * px * (1 - FEE)
                    turn += x["q"] * px
                    trades.append(px / x["e"] - 1 - 2 * FEE)
            if f["bull"][d] or regime == "none":
                equity = cash + sum(x["q"] * x["last"] for x in pos.values())
                pick = np.where((rank >= enter) & f["up"][d] & f["calm"][d] & np.isfinite(o[t]))[0]
                for i in [i for i in pick[np.argsort(-s[d, pick])] if i not in pos][: n - len(pos)]:
                    px = o[t, i] * (1 + SLIP)
                    spend = min(equity * gross / n, cash - equity * (1 - gross))
                    if spend <= equity * .2 * gross / n:
                        break
                    cash -= spend
                    turn += spend
                    pos[i] = dict(q=spend / px / (1 + FEE), e=px, last=px, miss=0, stop=px * (1 - stop) if stop else 0)
        for i in list(pos):
            x = pos[i]
            if not np.isfinite(c[t, i]):
                x["miss"] += 1
                if x["miss"] >= 5:
                    pos.pop(i)
                    cash += x["q"] * x["last"]
                    trades.append(x["last"] / x["e"] - 1)
                continue
            x["miss"] = 0
            if l[t, i] <= x["stop"]:
                pos.pop(i)
                px = min(o[t, i], x["stop"]) * (1 - SLIP)
                cash += x["q"] * px * (1 - FEE)
                turn += x["q"] * px
                trades.append(px / x["e"] - 1 - 2 * FEE)
                continue
            x["last"] = c[t, i]
        curve.append(cash + sum(x["q"] * x["last"] for x in pos.values()))
    return pd.Series(curve, index=dates[idx]), np.array(trades), turn


def report(name, eq, trades, turn, spy):
    line = f"{name:52s}"
    for a, b in SPANS:
        x = eq[a:b].pct_change().dropna()
        if len(x) < 50:
            continue
        g = (1 + x).cumprod()
        line += f" | {100 * (g.iloc[-1] ** (252 / len(x)) - 1):5.1f} {x.mean() / x.std() * 252 ** .5:5.2f} {100 * (1 - g / g.cummax()).max():4.0f}"
    if len(trades):
        years = len(eq) / 252
        line += f" | n/yr {len(trades) / years:4.0f} win {100 * (trades > 0).mean():3.0f} avg {100 * trades.mean():5.2f}%"
        r = eq.pct_change().dropna()
        b = spy.reindex(r.index)
        beta = np.cov(r, b)[0, 1] / b.var()
        alpha = r - beta * b
        line += f" | beta {beta:4.2f} alpha {25200 * alpha.mean():5.1f}%/yr t {alpha.mean() / alpha.std() * len(alpha) ** .5:4.1f}"
    print(line, flush=True)


def main():
    p = load(Path(sys.argv[1]))
    f = prepare(p)
    print("names", len(p["names"]), "sessions", len(p["dates"]), "eligible today", int(f["ok"][-1].sum()))
    dates = pd.DatetimeIndex(p["dates"])
    spy_ret = pd.Series(p["c"][:, f["spy"]], index=dates).pct_change()
    print(f"{'annual return %, sharpe, max drawdown %':52s}" + "".join(f" | {a[:4]}-{b[:4]}       " for a, b in SPANS))
    report("SPY buy and hold", (1 + spy_ret[SPANS[-1][0]:]).cumprod(), np.array([]), 0, spy_ret)
    tests = [dict(freq=q, n=n, regime=r) for q in ("W", "M") for n in (10, 20, 30) for r in ("buy", "exit", "none")]
    tests += [dict(freq="M", n=20, regime="buy", enter=e, keep=k) for e, k in ((.9, .8), (.9, .7), (.97, .85), (.95, .7))]
    tests += [dict(freq="M", n=20, regime="buy", score=x) for x in ("voladj", "blend")]
    tests += [dict(freq="M", n=20, regime="buy", stop=x) for x in (.10, .15, .20, .30)]
    for kw in tests:
        report(", ".join(f"{k} {v}" for k, v in kw.items()), *simulate(p, f, **kw), spy_ret)


if __name__ == "__main__":
    main()
