from datetime import date, timedelta
from decimal import Decimal as D
from types import SimpleNamespace
from unittest import TestCase

from app.services.fx_practice import (
    HOUR, MINUTE, advance, candidates, daily_halt, entry_time, outcome, report, snapshot,
)
from app.services.fx_quotes import Quote

DAY = date(2027, 1, 4)
START = entry_time(DAY)


def quote(pair="EURUSD", at=START, bid="1.1000", width="0.0001"):
    return Quote(pair=pair, source="stream", as_of=at, bid=D(bid), ask=D(bid)+D(width),
                 conversion_at=None if pair.endswith("USD") else at)


def journal():
    history = {START-HOUR-MINUTE+i*MINUTE: {
        p: "1.101" if i == 59 else "1.100" if i else "1.099"
        for p in ["EURUSD", "EURGBP", "EURJPY", "GBPUSD"]
    } for i in range(60)}
    return dict(opening="10000", pairs=candidates(history, START-HOUR-MINUTE))


class PracticeTests(TestCase):
    def test_dst_and_missing_history(self):
        self.assertEqual(START.hour, 14)
        self.assertEqual(entry_time(date(2027, 6, 7)).hour, 13)
        rows = journal()["pairs"]
        self.assertEqual(rows["USDJPY"]["reason"], "Missing minutes")
        self.assertEqual(rows["EURGBP"]["rank"], 1)

    def test_freeze_and_caps(self):
        j = journal()
        board = {p: quote(p) for p in j["pairs"]}
        advance(j, DAY, START, board, None)
        advance(j, DAY, START+timedelta(seconds=10), {"EURGBP": quote("EURGBP", bid="2")}, None)
        advance(j, DAY, START+MINUTE, {}, None)
        rows = j["pairs"]
        self.assertEqual(rows["EURGBP"]["entry"]["bid"], "1.1000")
        self.assertEqual(rows["EURUSD"]["reason"], "Currency limit")
        self.assertEqual(sum("units" in r for r in rows.values()), 3)
        self.assertLessEqual(rows["GBPUSD"]["units"]*D("1.1001"), D("1995"))

    def test_stale_and_wide(self):
        j = journal()
        board = {"EURUSD": quote(at=START-timedelta(seconds=1)),
                 "EURGBP": quote("EURGBP", width="0.001")}
        advance(j, DAY, START, board, None)
        advance(j, DAY, START+MINUTE, board, None)
        self.assertEqual(j["pairs"]["EURUSD"]["reason"], "No fresh quote")
        self.assertEqual(j["pairs"]["EURGBP"]["reason"], "Spread over 3 bp")

    def test_no_late_entry_or_stale_exit(self):
        j = journal()
        advance(j, DAY, START, {"EURUSD": quote()}, None)
        end = START+HOUR
        mark = SimpleNamespace(as_of=end, equity=D("9900"))
        self.assertFalse(advance(j, DAY, end, {"EURUSD": quote()}, mark))
        r = SimpleNamespace(day=DAY, journal=j, finished=False)
        status = report([r], end+MINUTE)
        self.assertIn("Exit overdue", status["sessions"][0]["issues"])
        self.assertIsNone(status["totals"]["shadow"])
        self.assertTrue(advance(j, DAY, end+MINUTE, {"EURUSD": quote(at=end+MINUTE)}, None))
        self.assertTrue(j["pairs"]["EURUSD"]["late"])
        r.finished = True
        stats = report([r], end+MINUTE)
        self.assertEqual(stats["sessions"][0]["account"], "-100")
        self.assertEqual(stats["all_priced"], "-0.18")
        self.assertEqual(stats["matched"], 0)
        self.assertIn("Late exit", stats["sessions"][0]["issues"])

    def test_spread_charged_once_and_stressed(self):
        for side in ("long", "short"):
            row = dict(side=side, units=10000, entry=snapshot(quote()))
            self.assertEqual(outcome(row, quote()), D("-1"))
            self.assertEqual(outcome(row, quote(), stress=True), D("-2"))


    def test_outage_is_not_zero_return(self):
        j = journal()
        mark = SimpleNamespace(as_of=START+HOUR, equity=D("10000"))
        self.assertTrue(advance(j, DAY, START+HOUR, {}, mark))
        r = SimpleNamespace(day=DAY, journal=j, finished=True)
        stats = report([r], START+HOUR)
        self.assertEqual(stats["matched"], 0)
        self.assertIsNone(stats["sessions"][0]["shadow"])
        self.assertIn("No usable data", stats["sessions"][0]["issues"])

    def test_loss_floor_and_latched_halt(self):
        account = SimpleNamespace(starting_cash=D(10000), diagnostics={})
        mark = SimpleNamespace(balance=D(9930), equity=D(9900))
        self.assertTrue(daily_halt(account, mark, D(-70), START))
        mark.equity += 1
        self.assertFalse(daily_halt(account, mark, D(-70), START))
        account.diagnostics = {"halted_day": DAY.isoformat()}
        self.assertTrue(daily_halt(account, mark, D(-70), START))
        j = dict(journal(), halted=True)
        advance(j, DAY, START, {"EURUSD": quote()}, None)
        advance(j, DAY, START+MINUTE, {}, None)
        self.assertEqual(j["pairs"]["EURUSD"]["reason"], "Daily loss limit")
        self.assertFalse(any("units" in row for row in j["pairs"].values()))

    def test_delay_relative_to_observed_entry(self):
        j = journal()
        first = START + timedelta(seconds=26)
        advance(j, DAY, first, {"EURUSD": quote(at=first)}, None)
        early = START + MINUTE
        advance(j, DAY, early, {"EURUSD": quote(at=early)}, None)
        row = j["pairs"]["EURUSD"]
        self.assertNotIn("delay", row)
        advance(j, DAY, first+MINUTE, {"EURUSD": quote(at=first+MINUTE)}, None)
        self.assertIn("delay", row)
        self.assertIn("spread_bp", row["entry"])

    def test_inverse_conversion_and_cross_losses(self):
        row = dict(side="long", units=10000, entry=snapshot(quote("USDJPY", bid="150", width="0.01")))
        q = quote("USDJPY", bid="149", width="0.01")
        self.assertEqual(outcome(row, q), D("-67.79"))
        self.assertEqual(outcome(row, q, stress=True), D("-68.46"))
        row["entry"] = snapshot(quote("EURGBP"))
        q = quote("EURGBP")
        q.usd_bid, q.usd_ask = D("1.2"), D("1.3")
        self.assertEqual(outcome(row, q), D("-1.30"))
        self.assertEqual(outcome(row, q, stress=True), D("-2.70"))

    def test_weekly_results_drawdown_and_best_day_dependence(self):
        records = []
        for i, value in enumerate([2, -3, 1, 4]):
            row = dict(units=1, entry=snapshot(quote()), exit=snapshot(quote()),
                       pnl=str(value), stressed=str(value-1))
            j = dict(opening="10000", closing="10001", ranked=True, pairs={"EURUSD": row})
            records.append(SimpleNamespace(day=DAY+timedelta(days=i), finished=True, journal=j))
        stats = report(records[::-1], START+timedelta(days=4))
        self.assertEqual(stats["weeks"][0]["shadow"], "4.00")
        self.assertEqual(stats["without_best_three"], "-3.00")
        self.assertEqual(stats["drawdown"]["shadow"], "3.00")
