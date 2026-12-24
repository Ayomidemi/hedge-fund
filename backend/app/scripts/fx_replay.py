"""Paper-only FX replay. Input is a folder of PAIR.gz JSON maps of UTC minute to [open, close]."""
import argparse
import gzip
import json
from collections import Counter, deque
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path
from types import SimpleNamespace

from app.core.fx_pairs import PAIRS
from app.services.fx import POLICY, START, ZERO, notional, profit
from app.services.fx_automation import candidate, exit_reason, fraction, session_block, TICK
from app.services.fx_quotes import Quote, with_conversion
from app.services.fx_rules import PROFILES, allocation, boundary, legs, trend_confirmed


class Book:
    def __init__(self, rules):
        self.rules = rules
        self.cash = self.high = self.equity = START
        self.drawdown = ZERO
        self.open = {}
        self.cooldown = {}
        self.exits = Counter()
        self.wins = 0
        self.day = None
        self.gaps = 0

    def step(self, now, board, history, ranked):
        if now.date() != self.day:
            self.day = now.date()
            self.floor = self.cash - START * fraction("daily_loss_pct")
            self.halt = False
        gross = floating = ZERO
        currencies, directional = Counter(), Counter()
        missing = False
        for pair, t in list(self.open.items()):
            q = board.get(pair)
            if not q:
                missing = True
                continue
            reason = exit_reason(t, q, now, history)
            pnl = profit(t, q)
            if reason:
                self.cash += pnl
                self.exits[reason] += 1
                self.wins += pnl > 0
                self.cooldown[pair] = now + timedelta(minutes=POLICY["cooldown_minutes"])
                del self.open[pair]
                continue
            floating += pnl
            value = notional(pair, t.units, q.bid if t.side == "long" else q.ask, q)
            gross += value
            self.record(pair, t.side, value, currencies, directional)
        if missing:
            self.gaps += 1
            return
        self.equity = self.cash + floating
        self.halt |= self.equity <= self.floor
        for (score, side, entry, distance), pair, trend, line in ranked:
            if (self.halt or len(self.open) >= POLICY["max_positions"]
                    or max(currencies.values(), default=ZERO) > self.equity * fraction("max_currency_pct")):
                break
            if (pair in self.open or self.cooldown.get(pair, now-timedelta(seconds=1)) >= now
                    or (self.rules.trend and not trend)):
                continue
            q = board[pair]
            budget = allocation(self.equity, gross, currencies, directional, pair, side,
                                self.rules.shared, POLICY)
            cost = D(1) if pair.startswith("USD") else q.ask * q.usd_ask
            units = int(min(budget/cost, self.equity*fraction("risk_pct")/(distance*q.usd_ask), 1_000_000))
            value = cost*units
            if units < 1 or value < self.equity*fraction("min_pair_pct"):
                continue
            sign = 1 if side == "long" else -1
            t = SimpleNamespace(pair=pair, side=side, entry=entry, units=units, origin="automatic",
                entry_as_of=now, opened_at=now, stop_price=(entry-sign*distance).quantize(TICK),
                target_price=(entry+sign*distance*2).quantize(TICK),
                signal={"failure_level": line if self.rules.failed_exit else None})
            after = self.equity + profit(t, q)
            if (after <= self.floor or gross + value > after * fraction("max_gross_pct")
                    or max(max(currencies.values(), default=ZERO),
                           max(currencies[pair[:3]], currencies[pair[3:]]) + value)
                    > after * fraction("max_currency_pct")):
                continue
            self.open[pair] = t
            self.equity = after
            gross += value
            self.record(pair, side, value, currencies, directional)
        self.high = max(self.high, self.equity)
        self.drawdown = max(self.drawdown, (self.high-self.equity)/self.high*100)

    @staticmethod
    def record(pair, side, value, currencies, directional):
        buy, sell = legs(pair, side)
        currencies[buy] += value
        currencies[sell] += value
        directional[buy, 1] += value
        directional[sell, -1] += value

    def result(self):
        return dict(net=str(self.equity-START), drawdown_pct=str(round(self.drawdown, 3)),
                    wins=self.wins, closed=sum(self.exits.values()), exits=dict(self.exits),
                    open=len(self.open), unmarked_minutes=self.gaps)


def replay(folder, start, end, spread):
    # Never use a minute's close before the next minute's opening quote.
    bars = {}
    for pair in PAIRS:
        with gzip.open(folder / (pair + ".gz"), "rt") as f:
            data = json.load(f)
        bars[pair] = {k:v for k,v in data.items() if start <= k < end}
        if not bars[pair]:
            raise ValueError("Missing history for " + pair)
    del data
    books = {key:Book(rule) for key,rule in PROFILES.items()}
    previous = None
    window = deque(maxlen=60)
    half = D(spread) / 20000
    for stamp in sorted(set().union(*bars.values())):
        now = datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc)
        if previous and now-previous != timedelta(minutes=1):
            window.clear()
        previous = now
        history = list(window)
        raw, closes = {}, {}
        for pair, series in bars.items():
            if stamp not in series:
                continue
            op, close = series[stamp]
            mid = D(str(op))
            raw[pair] = Quote(pair=pair, bid=mid*(1-half), ask=mid*(1+half), source="stream", as_of=now)
            closes[pair] = str(close)
        board = {p:q for p,q in with_conversion(raw, now).items() if q.bid}
        ranked = []
        if len(history) >= 15 and not session_block(now):
            recent = history[-15:]
            for pair,q in board.items():
                signal, _ = candidate(q, recent, now)
                if signal:
                    side = signal[1]
                    ranked.append((signal, pair, trend_confirmed(history, pair, side), boundary(history, pair, side)))
            ranked.sort(reverse=True)
        for book in books.values():
            book.step(now, board, history, ranked)
        window.append({p:closes[p] for p in board})
    return {"start":start, "end_exclusive":end, "spread_bps":spread,
            "bars":sum(map(len,bars.values())), "min_bars":min(map(len,bars.values())),
            "results":{name:b.result() for name,b in books.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("start")
    parser.add_argument("end")
    parser.add_argument("--spread", default="1")
    args = parser.parse_args()
    if not 0 < D(args.spread) < 3:
        parser.error("Specify a positive full spread below 3 bps")
    print(json.dumps(replay(args.folder, args.start, args.end, args.spread), indent=2))
