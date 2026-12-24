"""Exercise the actual FX HTTP routes and locks in an isolated Postgres schema."""
import asyncio
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from unittest import IsolatedAsyncioTestCase, skipUnless
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.auth import AuthenticatedUser, require_authenticated_user
from app.db.session import get_session
from app.main import app
from app.models import Base, FxAccount, FxMinute, FxRate, FxTrade, Portfolio, RetailAccount

from app.services.fx import overview
from app.services.fx_automation import cycle_account, minute_history, run_once
from app.services.fx_quotes import Quote, with_conversion

NOW = datetime(2026, 12, 22, 14, 0, 20, tzinfo=timezone.utc)


def tick(pair="EURUSD", bid="1.1010", at=NOW):
    return Quote(pair=pair, source="stream", bid=D(bid), ask=D(bid) + D("0.0001"), as_of=at)


def history(*pairs):
    return [{pair: mid for pair in pairs} for mid in ["1.1000"] * 13 + ["1.1005", "1.1008"]]


URL = os.environ.get("HF_TEST_DATABASE_URL")


@skipUnless(URL, "Requires disposable PostgreSQL")
class FxDeskTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.schema = "fx_test_" + uuid4().hex
        self.engine = create_async_engine(URL, connect_args={"server_settings": {"search_path": self.schema}})
        async with self.engine.begin() as conn:
            await conn.execute(CreateSchema(self.schema))
            await conn.run_sync(Base.metadata.create_all)
        self.factory = async_sessionmaker(self.engine, expire_on_commit=False, autoflush=False)
        self.user = "first"
        self.at = datetime.now(timezone.utc) - timedelta(minutes=5)
        self.daily = dict(result="success", base_code="USD", time_last_update_unix=int(self.at.timestamp()),
                          rates={"EUR": 0.8, "GBP": 0.8, "JPY": 150})
        self.feed = AsyncMock(return_value=self.daily)
        self.enterContext(patch("app.services.fx_quotes._daily_payload", self.feed))
        self.config = self.enterContext(patch("app.services.fx_quotes.settings"))
        self.config.hf_tiingo_fx_stream_enabled = False

        async def get_db():
            async with self.factory() as session:
                yield session

        app.dependency_overrides[get_session] = get_db
        app.dependency_overrides[require_authenticated_user] = lambda: AuthenticatedUser(self.user, None)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")

    async def asyncTearDown(self):
        app.dependency_overrides.clear()
        await self.client.aclose()
        async with self.engine.begin() as conn:
            await conn.execute(DropSchema(self.schema, cascade=True))
        await self.engine.dispose()

    def order(self, **kwargs):
        return dict(dict(pair="EURUSD", side="long", units=1000, price="1.25013",
                         source="daily", request_id=str(uuid4())), **kwargs)

    async def post(self, order):
        return await self.client.post("/api/fx/positions", json=order)

    async def test_open_mark_close_and_replay(self):
        entry = self.order()
        result = await self.post(entry)
        self.assertEqual(result.status_code, 200, result.text)
        desk = result.json()
        self.assertEqual(D(desk["equity"]), D("9999.74"))
        self.assertEqual(D(desk["balance"]), D("10000"))
        self.assertEqual(D(desk["available"]), D("8749.87"))
        trade_id = desk["positions"][0]["id"]
        self.daily["rates"]["EUR"] = 0.75
        self.daily["time_last_update_unix"] += 60
        mark = (await self.client.get("/api/fx")).json()
        self.assertEqual(D(mark["unrealized"]), D("83.07"))
        url = f"/api/fx/positions/{trade_id}/close"
        for _ in range(2):
            result = await self.client.post(url, json=dict(price="1.33320", source="daily"))
            self.assertEqual(result.status_code, 200, result.text)
            desk = result.json()
            self.assertEqual(D(desk["balance"]), D("10083.07"))
            self.assertEqual(desk["closed_count"], 1)
            self.assertEqual(desk["positions"], [])
        self.assertEqual((await self.post(entry)).json()["positions"], [])
        async with self.factory() as session:
            for model in (Portfolio, RetailAccount):
                self.assertEqual(await session.scalar(select(func.count()).select_from(model)), 0)

    async def test_duplicate_and_competing_entries_serialize(self):
        entry = self.order(units=5000)
        results = await asyncio.gather(self.post(entry), self.post(entry))
        self.assertEqual([r.status_code for r in results], [200, 200])
        self.assertEqual((await self.post(dict(entry, units=1))).status_code, 409)
        self.assertEqual((await self.post(self.order())).status_code, 409)
        self.user = "second"
        results = await asyncio.gather(self.post(entry), self.post(self.order(pair="GBPUSD", units=5000)))
        self.assertEqual(sorted(r.status_code for r in results), [200, 409])
        async with self.factory() as session:
            self.assertEqual(await session.scalar(select(func.count()).select_from(FxTrade)), 2)

    async def test_owner_isolation_and_validation(self):
        result = await self.post(self.order(side="short", price="1.24987"))
        position = result.json()["positions"][0]
        self.assertEqual(D(position["pnl"]), D("-0.26"))
        self.user = "another"
        self.assertEqual((await self.client.get("/api/fx")).json()["positions"], [])
        result = await self.client.post(f"/api/fx/positions/{position['id']}/close",
                                        json=dict(price="1.25013", source="daily"))
        self.assertEqual(result.status_code, 409)
        for bad in (dict(units=0), dict(pair="OTHER"), dict(units=0.5), dict(owner_id="first")):
            self.assertEqual((await self.post(self.order(**bad))).status_code, 422)
        self.assertEqual((await self.post(self.order(price="1.20"))).status_code, 409)

    async def test_no_fallback_from_stream_and_missing_marks_freeze_entries(self):
        self.config.hf_tiingo_fx_stream_enabled = True
        self.config.tiingo_fx_pairs = ("eurusd",)
        self.assertEqual((await self.post(self.order())).status_code, 409)
        now = datetime.now(timezone.utc)
        async with self.factory() as session:
            rate = FxRate(base_currency="EUR", quote_currency="USD", source="tiingo_stream", rate=D("1.25"),
                as_of=now, raw_payload={"message": {"service": "fx", "messageType": "A",
                "data": ["Q", "eurusd", now.isoformat(), 1, 1.24, 1.25, 1000000, 1.26]}})
            session.add(rate)
            await session.commit()
            trade = await self.post(self.order(source="stream", price="1.26"))
            self.assertEqual(trade.status_code, 200, trade.text)
            rate.is_stale = True
            await session.commit()
        desk = (await self.client.get("/api/fx")).json()
        self.assertIsNone(desk["equity"])
        self.assertIsNone(desk["positions"][0]["mark"])
        self.assertEqual((await self.post(self.order(pair="GBPUSD"))).status_code, 409)


    async def mode(self, mode):
        result = await self.client.post("/api/fx/mode", json={"mode": mode})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["trading_mode"], mode)
        return result.json()

    async def run_cycle(self, board, at=NOW):
        async with self.factory() as session:
            await cycle_account(session, self.user, board, history(*board), now=at)

    async def test_automatic_parallel_entries_and_exposure_limits_under_contention(self):
        await self.mode("automatic")
        self.assertEqual((await self.post(self.order())).status_code, 409)
        pairs = ["EURUSD", "GBPUSD", "NZDUSD", "AUDCAD", "USDCAD"]
        board = with_conversion({p: tick(p) for p in pairs}, NOW)
        await asyncio.gather(self.run_cycle(board), self.run_cycle(board))
        async with self.factory() as session:
            trades = list(await session.scalars(select(FxTrade)))
            self.assertEqual(len(trades), 3)
            self.assertEqual(sum("USD" in t.pair for t in trades), 2)
            self.assertEqual(len({t.pair for t in trades}), 3)
            for t in trades:
                self.assertEqual((t.origin, t.side), ("automatic", "long"))
                self.assertEqual(t.entry, board[t.pair].ask)
                self.assertLess(t.stop_price, t.entry)
                self.assertEqual(t.target_price - t.entry, (t.entry - t.stop_price) * 2)
                value = t.units if t.pair.startswith("USD") else t.entry * t.units * board[t.pair].usd_ask
                self.assertLessEqual(value, 2000)
                self.assertGreaterEqual(value, 99)
        self.user = "second"
        other = (await self.client.get("/api/fx")).json()
        self.assertEqual(other["trading_mode"], "manual")
        self.assertEqual(other["positions"], [])

    async def test_manual_switch_keeps_automatic_exits_and_blocks_reentry(self):
        await self.mode("automatic")
        await self.run_cycle({"EURUSD": tick()})
        await self.mode("manual")
        later = NOW + timedelta(seconds=10)
        await self.run_cycle({"EURUSD": tick(bid="1.11", at=later), "GBPUSD": tick("GBPUSD", at=later)}, later)
        result = await self.mode("automatic")
        self.assertEqual(result["positions"], [])
        self.assertEqual(result["history"][0]["exit_reason"], "take_profit")
        self.assertGreater(D(result["realized"]), 0)
        next_at = later + timedelta(seconds=10)
        await self.run_cycle({"EURUSD": tick(at=next_at)}, next_at)
        result = (await self.client.get("/api/fx")).json()
        self.assertEqual(result["positions"], [])
        self.assertEqual(result["diagnostics"]["reasons"]["Already held or in cooldown"], 1)

    async def test_loss_halt_survives_mode_changes_and_resets_next_day(self):
        await self.mode("automatic")
        await self.run_cycle({"EURUSD": tick()})
        later = NOW + timedelta(seconds=10)
        await self.run_cycle({"EURUSD": tick(bid="0.9", at=later)}, later)
        result = await self.mode("manual")
        self.assertEqual(result["history"][0]["exit_reason"], "stop_loss")
        self.assertLess(D(result["realized"]), -100)
        await self.mode("automatic")
        for hours, count in [(2, 0), (24, 1)]:
            at = NOW + timedelta(hours=hours)
            await self.run_cycle({"EURUSD": tick(at=at)}, at)
            result = (await self.client.get("/api/fx")).json()
            self.assertEqual(len(result["positions"]), count)
            if count == 0:
                self.assertIn("Daily loss", result["diagnostics"]["paused"])

    async def test_minutes_merge_only_current_ticks_and_exclude_incomplete_minute(self):
        async with self.factory() as session:
            self.assertEqual(await minute_history(session, {"EURUSD": tick()}, NOW), [])
            await minute_history(session, {"GBPUSD": tick("GBPUSD")}, NOW)
            later = NOW + timedelta(minutes=1)
            rows = await minute_history(session, {"EURUSD": tick()}, later)
            self.assertEqual(rows, [{"EURUSD": "1.10105", "GBPUSD": "1.10105"}])
            self.assertEqual(await minute_history(session, {}, later + timedelta(minutes=1)), [])
            self.assertEqual(await minute_history(session, {}, later + timedelta(minutes=15)), [])

    async def test_stale_position_blocks_new_entries_and_automatic_exit(self):
        await self.mode("automatic")
        await self.run_cycle({"EURUSD": tick()})
        later = NOW + timedelta(seconds=40)
        await self.run_cycle({"EURUSD": tick(bid="1.15"), "GBPUSD": tick("GBPUSD", at=later)}, later)
        async with self.factory() as session:
            account = await session.get(FxAccount, self.user)
            self.assertIn("Missing current prices", account.diagnostics["paused"])
            self.assertEqual((await session.scalars(select(FxTrade))).one().pair, "EURUSD")
            self.assertEqual(account.diagnostics["exits"], [])

    async def test_worker_uses_completed_marks_and_persists_a_short_with_exit(self):
        await self.mode("automatic")
        minute = NOW.replace(second=0)
        async with self.factory() as s:
            for i, mid in enumerate(["1.1000"] * 13 + ["1.0995", "1.0992"]):
                s.add(FxMinute(minute=minute - timedelta(minutes=15-i), prices={"EURUSD": mid}))
            await s.commit()
        with patch("app.services.fx_automation.datetime") as clock, patch(
            "app.services.fx_automation.prices", new_callable=AsyncMock
        ) as feed:
            clock.now.return_value = NOW
            feed.return_value = {"EURUSD": tick(bid="1.0989")}
            await run_once(self.factory)
            self.assertTrue(feed.call_args.kwargs["stream_only"])
            first = (await self.client.get("/api/fx")).json()
            trade = first["positions"][0]
            self.assertEqual((trade["side"], trade["origin"]), ("short", "automatic"))
            self.assertEqual(first["diagnostics"]["entries"], ["EURUSD"])
            await self.mode("manual")
            later = NOW + timedelta(seconds=11)
            clock.now.return_value = later
            feed.return_value = {"EURUSD": tick(bid="1.09", at=later)}
            await run_once(self.factory)
        last = (await self.client.get("/api/fx")).json()
        self.assertEqual(last["positions"], [])
        self.assertEqual(last["history"][0]["exit_reason"], "take_profit")
        self.assertEqual(D(last["history"][0]["exit_price"]), D("1.0901"))

    async def test_fx_dashboard_does_not_block_execution_and_preserves_snapshot(self):
        await self.mode("automatic")
        async with self.factory() as reader:
            first = await overview(reader, self.user)
            async with self.factory() as writer:
                book = await writer.scalar(select(FxAccount).where(
                    FxAccount.owner_id == self.user).with_for_update(nowait=True))
                book.trading_mode = "manual"
                await writer.commit()
            self.assertEqual(first.trading_mode, "automatic")
            self.assertEqual((await reader.get(FxAccount, self.user)).trading_mode, "automatic")
        self.assertEqual((await self.client.get("/api/fx")).json()["trading_mode"], "manual")

    async def test_automatic_trade_cannot_be_valued_or_closed_with_daily_prices(self):
        await self.mode("automatic")
        await self.run_cycle({"EURUSD": tick()})
        # Use a daily reference later than the entry so source alone rejects the fill.
        async with self.factory() as s:
            t = await s.scalar(select(FxTrade))
            t.entry_as_of = self.at - timedelta(minutes=10)
            await s.commit()
        desk = (await self.client.get("/api/fx")).json()
        self.assertIsNone(desk["positions"][0]["pnl"])
        self.assertIsNone(desk["available"])
        result = await self.client.post(f"/api/fx/positions/{t.id}/close",
                                        json=dict(price="1.24987", source="daily"))
        self.assertEqual(result.status_code, 409)
        self.assertIn("Tiingo", result.json()["detail"])

    async def test_prior_manual_currency_exposure_prevents_unrelated_auto_entry(self):
        await self.mode("automatic")
        async with self.factory() as s:
            s.add(FxTrade(owner_id=self.user, pair="EURUSD", side="long", units=4500, entry=D("1.101"),
                          request_id=uuid4(), opened_at=NOW, entry_as_of=NOW, entry_source="stream"))
            await s.commit()
        board = with_conversion({p: tick(p) for p in ["EURUSD", "AUDCAD", "USDCAD"]}, NOW)
        await self.run_cycle(board)
        desk = (await self.client.get("/api/fx")).json()
        self.assertEqual(len(desk["positions"]), 1)
        self.assertIn("currency exposure", desk["diagnostics"]["paused"])

    async def test_two_replicas_cannot_reuse_the_same_delayed_snapshot(self):
        await self.mode("automatic")
        async with self.factory() as session:
            await cycle_account(session, self.user, {"EURUSD":tick()}, [], now=NOW, observed_at=NOW)
            await cycle_account(session, self.user, {"EURUSD":tick()}, history("EURUSD"),
                                now=NOW + timedelta(seconds=1), observed_at=NOW)
            self.assertEqual(await session.scalar(select(func.count()).select_from(FxTrade)), 0)

    async def test_monitor_persists_only_fully_priced_marks(self):
        from app.workers.fx_monitor import check
        from app.models import FxDailyMark
        await self.mode("automatic")
        for _ in range(2):
            self.assertIn("worker_overdue", await check(self.factory))
        async with self.factory() as s:
            row = (await s.scalars(select(FxDailyMark))).one()
            self.assertEqual(row.equity, 10000)
            self.assertEqual(row.owner_id, self.user)
            saved = row.as_of
        await self.run_cycle({"EURUSD": tick()})
        self.assertIn("unpriced_position", await check(self.factory))
        async with self.factory() as s:
            self.assertEqual(await s.scalar(select(FxDailyMark.as_of)), saved)

    async def test_observation_is_idempotent_and_separate_from_both_accounts(self):
        from app.models import FxDailyMark, FxPracticeSession
        from app.services.fx_practice import observe, entry_time, coverage
        from app.core.fx_pairs import PAIRS
        day = datetime.now(timezone.utc).date() - timedelta(days=7)
        while day.weekday() >= 5:
            day -= timedelta(days=1)
        start = entry_time(day)
        async with self.factory() as s:
            s.add(FxAccount(owner_id=self.user, starting_cash=10000, trading_mode="automatic"))
            await s.flush()
            s.add(FxDailyMark(owner_id=self.user, day=day, balance=10000, equity=10000,
                              as_of=start, marks={}))
            for i in range(60):
                s.add(FxMinute(minute=start-timedelta(minutes=61-i),
                               prices={p: "1.102" if i == 59 and p == "EURUSD" else "1.10" for p in PAIRS}))
            await s.commit()
            self.assertEqual((await coverage(s, start))["complete"], 28)
            self.assertEqual((await coverage(s, start-timedelta(minutes=31)))["expected"], 30)
            self.assertEqual((await coverage(s, start-timedelta(hours=2)))["minutes"], 0)
        with patch("app.services.fx_practice.prices", new_callable=AsyncMock) as feed:
            feed.return_value = with_conversion({p: tick(p, at=start) for p in PAIRS}, start)
            await asyncio.gather(observe(self.factory, at=start), observe(self.factory, at=start))
            for i in range(1, 60):
                sample = start + timedelta(minutes=i)
                feed.return_value = {"EURUSD": tick(at=sample)}
                await observe(self.factory, at=sample)
            end = start + timedelta(hours=1)
            async with self.factory() as s:
                mark = await s.get(FxDailyMark, (self.user, day))
                mark.as_of = end
                await s.commit()
            feed.return_value = {"EURUSD": tick(at=end, bid="1.1020")}
            await observe(self.factory, at=end)
            await observe(self.factory, at=end)
        async with self.factory() as s:
            self.assertEqual(await s.scalar(select(func.count()).select_from(FxTrade)), 0)
            record = (await s.scalars(select(FxPracticeSession))).one()
            await s.delete(await s.get(FxMinute, start-timedelta(minutes=2)))
            await s.commit()
            self.assertEqual((await coverage(s, start))["complete"], 0)
            self.assertTrue(record.finished)
            self.assertEqual(len(record.journal["pairs"]), 28)
            account = await s.get(FxAccount, self.user)
            self.assertEqual(account.starting_cash, 10000)
            self.assertEqual(account.trading_mode, "automatic")
        report = (await self.client.get("/api/fx/practice")).json()
        self.assertEqual(report["matched"], 1)
        self.assertEqual(report["weeks"][0]["shadow"], report["totals"]["shadow"])
        self.assertEqual(report["sessions"][0]["covered"], 28)
        self.assertGreater(D(report["totals"]["shadow"]), D(report["totals"]["stress"]))
        self.user = "someone-else"
        other = (await self.client.get("/api/fx/practice")).json()
        self.assertEqual(other["sessions"], [])
        self.assertIsNone(other["latest"])
