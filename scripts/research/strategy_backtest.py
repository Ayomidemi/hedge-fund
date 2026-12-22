"""Daily-bar comparison of candidate entry and exit rules.

Input is a folder of Tiingo daily CSV files, including names that were later
delisted. Rules are selected on the train window and read once on the holdout.
Signals use the completed bar at t. Orders fill at the open of t+1. Costs match
paper execution: 10 bps slippage and 5 bps fees on each side.

    backend/.venv/bin/python scripts/research/strategy_backtest.py /tmp/hf_data
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ETFS = set("SPY QQQ IWM XLK XLF XLE XLV XLY XLP XLI XLU XLB XLRE XLC BIL SGOV RSP MTUM".split())
SLIP, FEE = 0.0010, 0.0005
TRAIN = ("2022-06-01", "2024-12-31")
HOLDOUT = ("2025-01-01", "2026-12-31")


def load(folder: Path):
    cache = folder / "panel.npz"
    if cache.exists():
        z = np.load(cache, allow_pickle=True)
        return {k: z[k] for k in z.files}
    spy = pd.read_csv(folder / "SPY.csv", parse_dates=["date"])
    dates = pd.DatetimeIndex(spy["date"])
    names, cols = [], {k: [] for k in ("o", "h", "l", "c", "raw", "dv", "v")}
    for path in sorted(folder.glob("*.csv")):
        if path.stat().st_size < 3000:
            continue
        try:
            f = pd.read_csv(path, parse_dates=["date"])
        except (ValueError, pd.errors.ParserError):
            continue
        if "adjClose" not in f or len(f) < 60:
            continue
        f = f.drop_duplicates("date").set_index("date").reindex(dates)
        names.append(path.stem)
        for key, col in (("o", "adjOpen"), ("h", "adjHigh"), ("l", "adjLow"), ("c", "adjClose"),
                         ("raw", "close"), ("v", "adjVolume")):
            cols[key].append(f[col].to_numpy("float32"))
        cols["dv"].append((f["close"] * f["volume"]).to_numpy("float32"))
    out = {k: np.array(v, dtype="float32").T for k, v in cols.items()}
    out["names"], out["dates"] = np.array(names), dates.to_numpy()
    np.savez(cache, **out)
    return out


def roll_mean(x, n):
    return pd.DataFrame(x).rolling(n, min_periods=n).mean().to_numpy("float32")


def roll_std(x, n):
    return pd.DataFrame(x).rolling(n, min_periods=n).std().to_numpy("float32")


def lag(x, n=1):
    y = np.full_like(x, np.nan)
    y[n:] = x[:-n]
    return y


def features(p):
    c, h, l = p["c"], p["h"], p["l"]
    pc = lag(c)
    f = {"ret": c / pc - 1}
    tr = np.fmax(h - l, np.fmax(abs(h - pc), abs(l - pc)))
    f["atr"] = roll_mean(tr, 14)
    f["adv"] = lag(roll_mean(p["dv"], 20))
    f["volr"] = p["v"] / lag(roll_mean(p["v"], 63))
    f["z"] = (f["ret"] - lag(roll_mean(f["ret"], 63))) / lag(roll_std(f["ret"], 63))
    f["sma200"], f["sma50"], f["sma5"] = roll_mean(c, 200), roll_mean(c, 50), roll_mean(c, 5)
    f["mom"] = lag(c, 21) / lag(c, 252) - 1
    f["mom6"] = lag(c, 5) / lag(c, 126) - 1
    f["hi252"] = pd.DataFrame(c).rolling(252, min_periods=200).max().to_numpy("float32")
    f["vol63"] = roll_std(f["ret"], 63)
    f["clv"] = (c - l) / np.where(h > l, h - l, np.nan)
    d = c - pc
    up, dn = pd.DataFrame(np.where(d > 0, d, 0)), pd.DataFrame(np.where(d < 0, -d, 0))
    a, b = up.ewm(alpha=0.5).mean().to_numpy(), dn.ewm(alpha=0.5).mean().to_numpy()
    f["rsi2"] = (100 * a / np.where(a + b > 0, a + b, np.nan)).astype("float32")
    spy = int(np.where(p["names"] == "SPY")[0][0])
    f["bull"] = c[:, spy] > f["sma200"][:, spy]
    f["stock"] = np.array([n not in ETFS for n in p["names"]])
    return f


@dataclass
class Rule:
    name: str
    signal: np.ndarray        # bool, T x N
    score: np.ndarray         # higher is taken first
    stop_atr: float | None = None
    stop_pct: float | None = None
    target_r: float | None = None
    scale_half: bool = False
    trail_atr: float | None = None
    max_hold: int = 20
    exit_signal: np.ndarray | None = None
    risk_pct: float = 0.005
    cap_pct: float = 0.10
    max_positions: int = 8
    gross: float = 0.80
    participation: float = 0.01


def simulate(p, f, r: Rule, start, end, capital=1_000_000.0, cash_yield=0.0):
    dates = pd.DatetimeIndex(p["dates"])
    idx = np.where((dates >= start) & (dates <= end))[0]
    o, h, l, c = p["o"], p["h"], p["l"], p["c"]
    cash, pos, curve, trades, used = capital, {}, [], [], []
    for t in idx:
        cash *= 1 + cash_yield / 252
        equity = cash + sum(x["q"] * (c[t - 1, i] if np.isfinite(c[t - 1, i]) else x["last"]) for i, x in pos.items())
        s = t - 1
        for i in [i for i, x in pos.items() if x["exit"]]:       # decided on the prior close
            px = o[t, i] if np.isfinite(o[t, i]) else pos[i]["last"]
            cash += close(pos.pop(i), px, t, trades, "rule")
        cand = np.where(r.signal[s] & np.isfinite(o[t]) & np.isfinite(f["atr"][s]))[0]
        cand = [i for i in cand[np.argsort(-r.score[s, cand])] if i not in pos]
        gross = sum(x["q"] * x["last"] for x in pos.values())
        for i in cand[: max(0, r.max_positions - len(pos))]:
            px = o[t, i] * (1 + SLIP)
            dist = r.stop_atr * f["atr"][s, i] if r.stop_atr else px * (r.stop_pct or 1.0)
            if not 0 < dist or dist >= px and r.stop_atr:
                continue
            qty = min(equity * r.cap_pct / px, f["adv"][s, i] * r.participation / px,
                      (equity * r.gross - gross) / px, cash / (px * (1 + FEE)))
            if r.stop_atr or r.stop_pct:
                qty = min(qty, equity * r.risk_pct / dist)
            qty = np.floor(qty)
            if qty < 1:
                continue
            cash -= qty * px * (1 + FEE)
            gross += qty * px
            pos[i] = dict(q=qty, q0=qty, e=px, stop=px - dist, risk=dist, t=t, last=px, exit=False, hi=px,
                          pnl=-qty * px * FEE, half=False, i=i)
        for i in list(pos):
            x = pos[i]
            if not np.isfinite(c[t, i]):
                x["miss"] = x.get("miss", 0) + 1
                if x["miss"] >= 5:                                # delisted: leave at the last price
                    cash += close(pos.pop(i), x["last"], t, trades, "delisted")
                continue
            if l[t, i] <= x["stop"]:                              # stop is assumed to print before a target
                px = min(o[t, i], x["stop"]) if x["t"] != t else x["stop"]
                cash += close(pos.pop(i), px, t, trades, "stop")
                continue
            if r.target_r and not x["half"] and h[t, i] >= x["e"] + r.target_r * x["risk"]:
                px = max(o[t, i], x["e"] + r.target_r * x["risk"]) if x["t"] != t else x["e"] + r.target_r * x["risk"]
                if r.scale_half:
                    sold = np.floor(x["q"] / 2)
                    fill = px * (1 - SLIP)
                    cash += sold * fill * (1 - FEE)
                    x["pnl"] += sold * (fill * (1 - FEE) - x["e"])
                    x["q"] -= sold
                    x["half"], x["stop"] = True, max(x["stop"], x["e"])
                else:
                    cash += close(pos.pop(i), px, t, trades, "target")
                    continue
            x["hi"], x["last"] = max(x["hi"], h[t, i]), c[t, i]
            if r.trail_atr:
                x["stop"] = max(x["stop"], x["hi"] - r.trail_atr * f["atr"][t, i])
            if t - x["t"] + 1 >= r.max_hold or (r.exit_signal is not None and r.exit_signal[t, i]):
                x["exit"] = True
        value = sum(x["q"] * x["last"] for x in pos.values())
        curve.append(cash + value)
        used.append(value / curve[-1])
    return stats(np.array(curve), trades, used, capital)


def close(x, px, t, trades, why):
    fill = px * (1 - SLIP)
    pnl = x["pnl"] + x["q"] * (fill * (1 - FEE) - x["e"])
    trades.append((pnl, pnl / (x["q0"] * x["e"]), t - x["t"], why))
    return x["q"] * fill * (1 - FEE)


def stats(curve, trades, used, capital):
    full = np.r_[capital, curve]
    d = np.diff(full) / full[:-1]
    pnl = np.array([x[0] for x in trades]) if trades else np.zeros(1)
    ret = np.array([x[1] for x in trades]) if trades else np.zeros(1)
    loss = -pnl[pnl < 0].sum()
    return dict(ret=100 * (curve[-1] / capital - 1),
                cagr=100 * ((curve[-1] / capital) ** (252 / len(curve)) - 1),
                sharpe=d.mean() / d.std() * 252 ** 0.5 if d.std() else 0.0,
                dd=100 * (1 - full / np.maximum.accumulate(full)).max(), trades=len(trades),
                win=100 * (pnl > 0).mean(), avg_bps=1e4 * ret.mean(),
                t=ret.mean() / ret.std() * len(ret) ** 0.5 if len(ret) > 2 and ret.std() else 0.0,
                pf=pnl[pnl > 0].sum() / loss if loss else float("inf"), used=100 * np.mean(used))


def rules(p, f):
    ok = f["stock"] & (p["raw"] >= 5)
    liquid = ok & (f["adv"] >= 20e6)
    bull = f["bull"][:, None]
    radar = (f["ret"] > 0) & ((f["ret"] >= 0.04) | (f["z"] >= 2.5)) & (f["volr"] >= 2)
    up = p["c"] > f["sma200"]
    rank = pd.DataFrame(np.where(liquid & np.isfinite(f["mom"]), f["mom"], np.nan)).rank(axis=1, pct=True).to_numpy()
    calm = f["vol63"] < 0.04
    now = dict(stop_pct=0.03, target_r=2, scale_half=True)
    yield Rule("current (ADV $0.5M, 3% stop, 5% cap)", ok & (f["adv"] >= 5e5) & radar, f["z"], **now, max_hold=5, cap_pct=.05, max_positions=5)
    yield Rule("current, ADV $20M", liquid & radar, f["z"], **now, max_hold=5, cap_pct=.05, max_positions=5)
    for k in (2.0, 3.0):
        yield Rule(f"radar, {k:g} ATR stop, 2R half, 20d", liquid & radar, f["z"], stop_atr=k, target_r=2, scale_half=True, max_hold=20)
        yield Rule(f"radar + uptrend + bull, {k:g} ATR, trail, 40d", liquid & radar & up & bull, f["z"], stop_atr=k, trail_atr=k + 1, max_hold=40)
    high = p["c"] >= f["hi252"] * 0.999
    yield Rule("252d high + 1.5x volume, 3 ATR trail 4, 60d", liquid & bull & high & (f["volr"] >= 1.5) & (f["clv"] > .6), f["mom6"], stop_atr=3, trail_atr=4, max_hold=60, max_positions=12)
    dip = liquid & up & (f["rsi2"] < 10) & (p["c"] > p["raw"] * 0)
    snap = p["c"] > f["sma5"]
    yield Rule("dip in uptrend, exit > 5d mean, no stop", dip & bull, -f["rsi2"], exit_signal=snap, max_hold=10, max_positions=10, cap_pct=.08)
    yield Rule("dip in top-30% momentum, bull, 3 ATR stop", dip & bull & (rank > .7), rank, exit_signal=snap, stop_atr=3, max_hold=10, max_positions=10, cap_pct=.08, risk_pct=.01)
    for hold, n in ((21, 20), (42, 20), (63, 20)):
        yield Rule(f"top-5% 12-1 momentum, bull, calm, {n} names, {hold}d", liquid & bull & (rank > .95) & up & calm, f["mom"], max_hold=hold, max_positions=n, cap_pct=.95 / n, gross=.95)
    yield Rule("top-10% momentum, 3 ATR trail 5, 60d, 15 names", liquid & bull & (rank > .9) & up & calm, rank, stop_atr=3, trail_atr=5, max_hold=60, max_positions=15, cap_pct=.065, gross=.95)


def main():
    p = load(Path(sys.argv[1]))
    f = features(p)
    print("names", len(p["names"]), "days", len(p["dates"]))
    show = lambda n, a, b: print(f"{n:58s}" + "".join(
        f" | {x['cagr']:6.1f}%/yr sh {x['sharpe']:5.2f} dd {x['dd']:4.1f} n {x['trades']:5d} win {x['win']:3.0f} avg {x['avg_bps']:5.0f}bp t {x['t']:4.1f} use {x['used']:3.0f}%" for x in (a, b)))
    print(f"{'':58s} | TRAIN {TRAIN} | HOLDOUT {HOLDOUT}")
    spy = int(np.where(p["names"] == "SPY")[0][0])
    held = np.zeros_like(p["c"], bool)
    held[:, spy] = True
    hold = Rule("SPY buy and hold", held, p["c"], max_hold=10 ** 6, cap_pct=1, gross=1, max_positions=1)
    for r in [hold, *rules(p, f)]:
        show(r.name, simulate(p, f, r, *TRAIN), simulate(p, f, r, *HOLDOUT))


if __name__ == "__main__":
    main()
