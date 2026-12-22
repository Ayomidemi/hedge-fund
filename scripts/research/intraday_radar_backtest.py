"""Replay the radar entry on 5-minute bars, close to how the live fund trades.

A random sample of liquid names (chosen by turnover before the test window) is
scanned every 5 minutes. The first bar with a day move >= 4% and volume >= 2x
the usual full-day volume, or >= 2x the usual volume by that time of day, is a
signal. The order fills on the next bar.

    backend/.venv/bin/python scripts/research/intraday_radar_backtest.py /tmp/hf_data /tmp/hf_5min
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SLIP, FEE = 0.0010, 0.0005


def outcome(o, h, l, c, j, stop_pct, target_pct, last):
    """Half at the target, the stop then moves to entry. Returns the net trade return."""
    entry = o[j] * (1 + SLIP)
    stop, target, half, got = entry * (1 - stop_pct), entry * (1 + target_pct), False, 0.0
    for k in range(j, last + 1):
        if l[k] <= stop:
            px = min(o[k], stop) if k > j else stop
            return got + (0.5 if half else 1) * (px * (1 - SLIP) / entry - 1) - 2 * FEE
        if not half and target_pct and h[k] >= target:
            got, half, stop = 0.5 * (max(o[k], target) * (1 - SLIP) / entry - 1), True, max(stop, entry)
    return got + (0.5 if half else 1) * (c[last] * (1 - SLIP) / entry - 1) - 2 * FEE


def main():
    daily, bars = Path(sys.argv[1]), Path(sys.argv[2])
    rows = []
    for path in sorted(bars.glob("*.csv")):
        if path.stat().st_size < 5000:
            continue
        b = pd.read_csv(path)
        b["date"] = pd.to_datetime(b["date"], utc=True).dt.tz_convert("America/New_York")
        d = pd.read_csv(daily / path.name, parse_dates=["date"])
        prev = dict(zip(d["date"].dt.date, d["close"].shift(1) / d["splitFactor"]))
        b["day"] = b["date"].dt.date
        days = [g for _, g in b.groupby("day")]
        start = np.cumsum([0] + [len(g) for g in days])
        o, h, l, c, v = (b[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
        cum = [np.cumsum(v[start[i]:start[i + 1]]) for i in range(len(days))]
        for i in range(20, len(days)):
            pc = prev.get(days[i]["day"].iloc[0])
            if not pc or not np.isfinite(pc) or pc < 5:
                continue
            base = cum[i - 20:i]
            full = np.mean([x[-1] for x in base])
            a = start[i]
            for k in range(1, start[i + 1] - a - 1):
                move = c[a + k] / pc - 1
                if move < 0.04:
                    continue
                so_far = np.mean([x[min(k, len(x) - 1)] for x in base])
                loose = so_far > 0 and cum[i][k] / so_far >= 2
                if not loose:
                    continue
                strict = full > 0 and cum[i][k] / full >= 2
                end = start[min(i + 6, len(days))] - 1
                same = start[i + 1] - 1
                rows.append((path.stem, days[i]["day"].iloc[0], k, move, strict,
                             outcome(o, h, l, c, a + k + 1, .03, .06, end),
                             outcome(o, h, l, c, a + k + 1, .03, .06, same),
                             outcome(o, h, l, c, a + k + 1, .08, .16, end),
                             outcome(o, h, l, c, a + k + 1, .99, 0, same)))
                break
    r = pd.DataFrame(rows, columns=["t", "day", "k", "move", "strict", "live 3/6 5d", "3/6 same day", "8/16 5d", "to close"])
    print("signals", len(r), "names", r["t"].nunique(), "days", r["day"].nunique(), r["day"].min(), r["day"].max())
    for label, g in (("all", r), ("full-day volume already 2x", r[r["strict"]]), ("first hour", r[r["k"] < 12]),
                     ("after first hour", r[r["k"] >= 12]), ("move 4-6%", r[r["move"] < .06]), ("move > 10%", r[r["move"] > .1])):
        line = f"{label:28s} n {len(g):5d}"
        for col in r.columns[5:]:
            by_day = g.groupby("day")[col].mean()          # same-day trades are not independent
            line += f" | {col}: {1e4 * g[col].mean():6.0f}bp win {100 * (g[col] > 0).mean():3.0f}% t {by_day.mean() / by_day.std() * len(by_day) ** .5:5.2f}"
        print(line)


if __name__ == "__main__":
    main()
