import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.market_data.tiingo_stream import _run_fx_subscription, parse_fx_message
from app.services.fx import Execution, FxError, fill_price, profit
from app.services.fx_automation import candidate, exit_reason, session_block
from app.services.fx_quotes import PAIRS, Quote, daily_quote, stream_quote, with_conversion

NOW = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)


class FxPricingTests(TestCase):
    def test_daily_reference_inversion_and_spread(self):
        payload = dict(result="success", base_code="USD", time_last_update_unix=NOW.timestamp(),
                       rates={"EUR": 0.8, "JPY": 150})
        eur = daily_quote("EURUSD", payload, NOW)
        self.assertEqual((eur.bid, eur.ask), (D("1.24987"), D("1.25013")))
        yen = daily_quote("USDJPY", payload, NOW)
        self.assertEqual((yen.bid, yen.ask), (D("149.985"), D("150.015")))
        self.assertFalse(daily_quote("USDCHF", payload, NOW).usable(NOW))
        for bad in ({"base_code": "GBP"}, {"time_last_update_unix": None},
                    {"time_last_update_unix": NOW.timestamp()+5}, {"rates": {"EUR": "NaN"}},
                    {"time_last_update_unix": NOW.timestamp()-27*3600}):
            self.assertIsNone(daily_quote("EURUSD", {**payload, **bad}, NOW).ask)

    def test_stream_requires_fresh_uncrossed_two_sided_quotes(self):
        msg = {"service": "fx", "messageType": "A",
               "data": ["Q", "eurusd", NOW.isoformat(), 1, "1.1", "1.11", 1000000, "1.12"]}
        row = SimpleNamespace(source="tiingo_stream", is_stale=False, as_of=NOW,
                              raw_payload={"message": msg}, rate=D("1.11"))
        q = stream_quote("EURUSD", row, NOW)
        self.assertEqual((q.bid, q.ask), (D("1.1"), D("1.12")))
        self.assertIsNone(stream_quote("GBPUSD", row, NOW).bid)
        self.assertIsNone(stream_quote("EURUSD", row, NOW+timedelta(seconds=61)).bid)
        self.assertIsNone(stream_quote("EURUSD", row, NOW-timedelta(seconds=1)).bid)
        msg["data"][4] = "1.13"
        self.assertIsNone(stream_quote("EURUSD", row, NOW).ask)

    def test_convert_usd_base_profit_and_loss_at_opposite_sides(self):
        quote = Quote(pair="USDJPY", bid=D("150"), ask=D("150.1"), source="stream", as_of=NOW)
        trade = SimpleNamespace(pair="USDJPY", entry=D("149"), units=10000, side="long")
        self.assertEqual(profit(trade, quote), D("66.62"))
        trade.side = "short"
        self.assertEqual(profit(trade, quote), D("-73.33"))

    def test_review_protects_against_worse_prices_and_feed_changes(self):
        quote = Quote(pair="EURUSD", bid=D("1.09"), ask=D("1.11"), source="stream", as_of=NOW)
        for buy in (True, False):
            with self.assertRaises(FxError):
                fill_price(quote, Execution(source="stream", price=D("1.10")), buy, NOW)
        with self.assertRaises(FxError):
            fill_price(quote, Execution(source="daily", price=D("1.20")), True, NOW)
        self.assertEqual(fill_price(quote, Execution(source="stream", price=D("1.12")), True, NOW), D("1.11"))


    def test_conversion_uses_right_side_and_rejects_missing_or_mismatched_leg(self):
        self.assertEqual(len(set(PAIRS)), 28)
        cross = Quote(pair="EURGBP", source="stream", bid=D("0.86"), ask=D("0.861"), as_of=NOW)
        leg = Quote(pair="GBPUSD", source="stream", bid=D("1.24"), ask=D("1.25"), as_of=NOW)
        trade = SimpleNamespace(pair="EURGBP", units=1000, side="long", entry=D("0.85"))
        q = with_conversion({"EURGBP": cross, "GBPUSD": leg}, NOW)["EURGBP"]
        self.assertEqual(profit(trade, q), D("12.40"))
        trade.side = "short"
        self.assertEqual(profit(trade, q), D("-13.75"))
        for other in ({}, {"GBPUSD": leg.model_copy(update={"source": "daily"})},
                      {"GBPUSD": leg.model_copy(update={"as_of": NOW - timedelta(seconds=31)})}):
            self.assertIsNone(with_conversion({"EURGBP": cross, **other}, NOW)["EURGBP"].bid)
        yen = Quote(pair="USDJPY", source="stream", bid=D(150), ask=D("150.1"), as_of=NOW)
        pair = Quote(pair="EURJPY", source="stream", bid=D(170), ask=D("170.1"), as_of=NOW)
        q = with_conversion({"EURJPY": pair, "USDJPY": yen}, NOW)["EURJPY"]
        self.assertEqual((q.usd_bid, q.usd_ask), (1 / yen.ask, 1 / yen.bid))

    def test_breakout_requires_new_confirmation_fresh_price_and_history(self):
        q = Quote(pair="EURUSD", source="stream", bid=D("1.0989"), ask=D("1.0990"), as_of=NOW)
        rows = [{"EURUSD": mid} for mid in ["1.1000"] * 13 + ["1.0995", "1.0992"]]
        self.assertEqual(candidate(q, rows, NOW)[0][1], "short")
        for changes in ({"source": "daily"}, {"ask": D("1.0999")}, {"as_of": NOW - timedelta(seconds=1)},
                        {"conversion_at": NOW - timedelta(seconds=31)}, {"bid": None}):
            self.assertIsNone(candidate(q.model_copy(update=changes), rows, NOW)[0])
        for incomplete in (rows[:-1], [{}] + rows[1:], rows[:13] + rows[:1] + rows[-1:]):
            self.assertIsNone(candidate(q, incomplete, NOW)[0])

    def test_exit_uses_cover_side_requires_new_tick_and_respects_manual_entries(self):
        q = Quote(pair="GBPUSD", source="stream", bid=D("1.1"), ask=D("1.1001"), as_of=NOW)
        t = SimpleNamespace(origin="automatic", side="short", entry_as_of=NOW - timedelta(minutes=1),
                            opened_at=NOW, stop_price=q.ask, target_price=D("1.09"))
        self.assertEqual(exit_reason(t, q, NOW), "stop_loss")
        t.stop_price = D("1.11")
        t.opened_at = NOW - timedelta(hours=4)
        self.assertEqual(exit_reason(t, q, NOW), "time_limit")
        self.assertIsNone(exit_reason(t, q, NOW + timedelta(seconds=31)))
        t.entry_as_of = NOW
        self.assertIsNone(exit_reason(t, q, NOW))
        friday = NOW + timedelta(days=3, hours=9)
        self.assertTrue(session_block(friday))
        self.assertTrue(session_block(NOW + timedelta(hours=9)))
        q.as_of = friday
        self.assertEqual(exit_reason(t, q, friday), "weekend")
        t.origin = "manual"
        self.assertIsNone(exit_reason(t, q, friday))

    def test_stream_rejects_mismatched_or_corrupt_provider_evidence(self):
        data = ["Q", "eurusd", NOW.isoformat(), 1000000, 1.1, 1.10005, 1000000, 1.1001]
        msg = {"service": "fx", "messageType": "A", "data": data}
        row = SimpleNamespace(source="tiingo_stream", is_stale=False, as_of=NOW,
                              raw_payload={"message": msg}, rate=D("1.10005"))
        self.assertTrue(stream_quote("EURUSD", row, NOW).usable(NOW))
        for index, bad in [(1, "usd$23"), (4, "NaN"), (5, "1.5"), (7, 1000000)]:
            broken = data.copy()
            broken[index] = bad
            self.assertIsNone(parse_fx_message(dict(msg, data=broken), received_at=NOW))
        data[2] = (NOW - timedelta(minutes=3)).isoformat()
        self.assertFalse(stream_quote("EURUSD", row, NOW).usable(NOW))
        row.raw_payload = ["invalid"]
        self.assertFalse(stream_quote("EURUSD", row, NOW).usable(NOW))

    def test_bad_minute_is_rejected_without_breaking_other_pairs(self):
        q = Quote(pair="EURUSD", source="stream", bid=D("1.101"), ask=D("1.1011"), as_of=NOW)
        for bad in [None, "NaN", "bad", "-1", "Infinity"]:
            rows = [{"EURUSD": bad}] + [{"EURUSD": "1.100"}] * 14
            self.assertEqual(candidate(q, rows, NOW), (None, "Invalid price history"))


class FxSocketTests(IsolatedAsyncioTestCase):
    async def test_slow_database_does_not_block_new_quotes(self):
        websocket = AsyncMock()
        connect = MagicMock()
        connect.return_value.__aenter__.return_value = websocket
        messages = asyncio.Queue()
        websocket.recv.side_effect = messages.get
        def tick(at, pair="eurusd"):
            return {"service": "fx", "messageType": "A", "data":
                    ["Q", pair, at.isoformat(), 1, 1.1, 1.10005, 1, 1.1001]}
        at = datetime.now(timezone.utc) - timedelta(seconds=5)
        messages.put_nowait(tick(at))
        first, unlock, second = asyncio.Event(), asyncio.Event(), asyncio.Event()
        batches = []
        async def write(_, batch):
            batches.append(batch)
            if len(batches) == 1:
                first.set()
                await unlock.wait()
            else:
                second.set()
        with patch("app.services.market_data.tiingo_stream.settings") as settings, patch(
            "app.services.market_data.tiingo_stream._flush_fx_rates", write
        ):
            settings.tiingo_fx_threshold_level = 5
            settings.tiingo_stream_flush_seconds = 0.01
            task = asyncio.create_task(_run_fx_subscription(connect=connect, token="test",
                pairs=["eurusd"], session_factory=None))
            try:
                await asyncio.wait_for(first.wait(), 2)
                newest = at + timedelta(seconds=2)
                messages.put_nowait(tick(newest))
                messages.put_nowait(tick(at + timedelta(seconds=1)))
                messages.put_nowait(tick(newest, "gbpusd"))
                async with asyncio.timeout(2):
                    while not messages.empty():
                        await asyncio.sleep(0.001)
                unlock.set()
                await asyncio.wait_for(second.wait(), 2)
                self.assertEqual(set(batches[1]), {("EUR", "USD")})
                self.assertEqual(batches[1][("EUR", "USD")].as_of, newest)
                self.assertEqual(batches[0][("EUR", "USD")].as_of, at)
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    async def test_cancelled_or_stuck_pass_cannot_end_scheduler(self):
        from app.services.fx_automation import supervised_pass
        with patch("app.services.fx_automation._pass", side_effect=asyncio.CancelledError):
            with self.assertRaises(RuntimeError):
                await supervised_pass()
        with patch("app.services.fx_automation._pass", new=asyncio.Event().wait):
            with self.assertRaises(TimeoutError):
                await supervised_pass(timeout=0.01)
        with patch("app.services.fx_automation._pass") as normal:
            await supervised_pass()
            normal.assert_awaited_once()

class FxRuleTests(TestCase):
    def test_trend_excludes_breakout_window_and_requires_complete_history(self):
        from app.services.fx_rules import trend_confirmed
        history = [{"EURUSD": str(100 + i)} for i in range(45)] + [{"EURUSD": "1"}] * 15
        self.assertTrue(trend_confirmed(history, "EURUSD", "long"))
        self.assertFalse(trend_confirmed(history, "EURUSD", "short"))
        self.assertFalse(trend_confirmed(history[1:], "EURUSD", "long"))
        history[30] = {}
        self.assertFalse(trend_confirmed(history, "EURUSD", "long"))

    def test_directional_budget_checks_both_legs(self):
        from collections import Counter
        from app.services.fx_rules import allocation
        from app.services.fx import POLICY
        def available(pair, side):
            return allocation(D(10000), D(1600), Counter(GBP=1600, USD=1600),
                              Counter({("GBP",1):1600, ("USD",-1):1600}), pair, side, True, POLICY)
        self.assertEqual(available("GBPJPY","long"), 395)
        self.assertEqual(available("EURGBP","short"), 395)
        self.assertEqual(available("USDCHF","short"), 395)
        self.assertEqual(available("GBPJPY","short"), 1995)

    def test_failure_exit_requires_two_completed_post_entry_closes(self):
        from app.services.fx_rules import failed_breakout
        t = SimpleNamespace(pair="EURUSD", side="long", opened_at=NOW-timedelta(seconds=119),
                            signal={"failure_level":"1.20"})
        below = {"EURUSD":"1.19"}
        above = {"EURUSD":"1.21"}
        self.assertFalse(failed_breakout(t,[below, below],NOW))
        t.opened_at -= timedelta(minutes=1)
        self.assertTrue(failed_breakout(t,[below, below],NOW))
        self.assertFalse(failed_breakout(t,[above, below],NOW))
        t.side = "short"
        self.assertTrue(failed_breakout(t,[above, above],NOW))
        t.signal = {}
        self.assertFalse(failed_breakout(t,[above, above],NOW))

    def test_watchdog_detects_stale_worker_and_overdue_unmarked_exit(self):
        from app.workers.fx_monitor import assess
        account = SimpleNamespace(trading_mode="manual",last_cycle_at=NOW-timedelta(minutes=2))
        t = SimpleNamespace(origin="automatic",pair="EURUSD", opened_at=NOW-timedelta(hours=5))
        alerts, marks = assess(account,[t],{},NOW)
        self.assertEqual(alerts, {"worker_overdue","feed_stale","exit_overdue","unpriced_position"})
        self.assertFalse(marks)


class FxStreamDeadlineTests(IsolatedAsyncioTestCase):
    async def test_heartbeat_without_prices_cannot_extend_subscription(self):
        from app.services.market_data import tiingo_stream as stream
        connect = MagicMock()
        socket = connect.return_value.__aenter__.return_value
        async def heartbeat():
            await asyncio.sleep(.001)
            return {"messageType": "H"}
        socket.recv.side_effect = heartbeat
        with patch.object(stream, "FX_QUOTE_TIMEOUT", .05):
            with self.assertRaises(ExceptionGroup) as result:
                await asyncio.wait_for(stream._run_fx_subscription(
                    connect=connect, token="test", pairs=["eurusd"], session_factory=None), 2)
        self.assertEqual(stream._failure_type(result.exception), "TimeoutError")
