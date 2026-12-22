"""Both accounts run the monthly ETF rule end to end on a real database."""
import os
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from unittest import IsolatedAsyncioTestCase, skipUnless
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateSchema, DropSchema

import app.main  # noqa: F401
from app.api.schemas.paper_fund import PaperStart
from app.core.auth import AuthenticatedUser
from app.models import (
    Base, CashLedgerEntry, Instrument, InstrumentQuote, InvestManagedOrder, MarketPriceBar, PaperCycleEvent, PaperFundRun, PaperOrder,
    RadarHistoryPreparation, RadarRun, RadarSnapshot, RetailAccount, RetailPosition, RetailTransaction, Trade,
)
from app.services.attribution.performance import build_attribution_report
from app.services.invest.automation import cycle_account
from app.services.maintenance import prune
from app.services.paper_fund.engine import cycle, start_run
from app.services.portfolio.operating_core import get_or_create_default_portfolio
from app.services.strategy import live
from app.services.strategy.core import CORE_ETFS, STRATEGY_TICKERS

URL = os.environ.get("HF_TEST_DATABASE_URL")
# Past dates: the Capital ledger ignores entries dated after the real today.
OPEN = datetime(2026, 11, 17, 15, 0, tzinfo=timezone.utc)


@skipUnless(URL, "Requires a disposable PostgreSQL database.")
class StrategyAccountTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.schema = "hf_strategy_" + uuid4().hex
        self.engine = create_async_engine(URL, connect_args={"server_settings": {"search_path": self.schema}})
        async with self.engine.begin() as conn:
            await conn.execute(CreateSchema(self.schema))
            await conn.run_sync(Base.metadata.create_all)
        self.factory = async_sessionmaker(self.engine, expire_on_commit=False, autoflush=False)
        self.user = AuthenticatedUser(id="strategy-" + uuid4().hex, email=None)
        live._history_cache.clear()
        async with self.factory() as session:
            await live.ensure_instruments(session)
            await live.ensure_instruments(session)
            self.ids = {i.ticker: i.id for i in await session.scalars(select(Instrument))}
            self.assertEqual(set(self.ids), set(STRATEGY_TICKERS))
            portfolio = await get_or_create_default_portfolio(session, self.user)
            opening = await session.scalar(select(CashLedgerEntry).where(CashLedgerEntry.portfolio_id == portfolio.id))
            if opening is None:
                session.add(CashLedgerEntry(portfolio_id=portfolio.id, entry_date=date(2026, 11, 16), amount=D("1000000"), currency="USD",
                                            entry_type="initial_capital", platform="paper"))
            else:
                opening.amount = D("1000000")
                opening.entry_date = date(2026, 11, 16)
            portfolio.initial_capital = D("1000000")
            self.account_id = uuid4()
            session.add(RetailAccount(id=self.account_id, user_id=self.user.id, account_number=uuid4().hex[:12], broker_account_id=uuid4().hex,
                                      cash_balance=D("1000000"), trading_mode="automatic", automation_status="running"))
            await session.commit()
        await self.bars(date(2026, 11, 16), up={"SPY"})

    async def asyncTearDown(self):
        live._history_cache.clear()
        async with self.engine.begin() as conn:
            await conn.execute(DropSchema(self.schema, cascade=True))
        await self.engine.dispose()

    async def bars(self, end, up, dividend_on=None):
        from sqlalchemy import delete
        async with self.factory() as session:
            await session.execute(delete(MarketPriceBar))
            for n, ticker in enumerate(STRATEGY_TICKERS):
                day, k = end, 0
                while k < 300:
                    if day.weekday() < 5:
                        slope = 0 if ticker == "BIL" else (0.05 if ticker in up else -0.05)
                        price = D(str(round(100 - slope * k + (0 if ticker == "BIL" else (k * (n + 2)) % 3 * 0.1), 4)))
                        session.add(MarketPriceBar(instrument_id=self.ids[ticker], bar_date=day, source="tiingo", close_price=price,
                            adjusted_close_price=price, volume=80_000_000, currency="USD",
                            raw_payload={"close": float(price), "divCash": 0.3 if ticker == "BIL" and day == dividend_on else 0.0}))
                        k += 1
                    day -= timedelta(days=1)
            await session.commit()
        live._history_cache.clear()

    async def quotes(self, at):
        async with self.factory() as session:
            for instrument_id in self.ids.values():
                row = await session.scalar(select(InstrumentQuote).where(InstrumentQuote.instrument_id == instrument_id))
                if row is None:
                    row = InstrumentQuote(instrument_id=instrument_id, currency="USD", source="tiingo_reference")
                    session.add(row)
                row.price, row.previous_close, row.as_of, row.is_stale = D("100"), D("100"), at, False
                row.raw_payload = {"timestamp": at.isoformat(), "tngoLast": 100}
            await session.commit()

    async def tick(self, at):
        await self.quotes(at)
        async with self.factory() as session:
            await cycle(session, self.user.id, now=at + timedelta(seconds=1), include_overview=False)
        async with self.factory() as session:
            await cycle_account(session, self.account_id, now=at + timedelta(seconds=1))

    async def open_positions(self):
        async with self.factory() as session:
            capital = {o.ticker for o in await session.scalars(select(PaperOrder).where(PaperOrder.status == "open"))}
            invest = {o.ticker for o in await session.scalars(select(InvestManagedOrder).where(InvestManagedOrder.status == "open"))}
            return capital, invest

    async def test_both_accounts_buy_collect_interest_and_rotate(self):
        async with self.factory() as session:
            await start_run(session, self.user.id, PaperStart(), now=OPEN - timedelta(minutes=5))
        await self.tick(OPEN)
        self.assertEqual(await self.open_positions(), (set(), set()))
        await self.tick(OPEN + timedelta(seconds=30))
        self.assertEqual(await self.open_positions(), ({"SPY", "BIL"}, {"SPY", "BIL"}))
        for minutes in (1, 2, 3):
            await self.tick(OPEN + timedelta(minutes=minutes))
        async with self.factory() as session:
            self.assertEqual(await session.scalar(select(func.count()).select_from(PaperOrder)), 2)
            self.assertEqual(await session.scalar(select(func.count()).select_from(InvestManagedOrder)), 2)
            self.assertEqual(await session.scalar(select(func.count()).select_from(Trade)), 2)
            account = await session.get(RetailAccount, self.account_id)
            self.assertTrue(D("200000") <= account.cash_balance < D("225000"), account.cash_balance)
            self.assertEqual(account.reserved_cash, D("0"))
            cash = await session.scalar(select(func.sum(CashLedgerEntry.amount)))
            self.assertTrue(D("200000") <= cash < D("220000"), cash)
            run = await session.scalar(select(PaperFundRun))
            self.assertGreater(run.ends_at, OPEN + timedelta(days=3000))
            self.assertEqual(run.status, "running")

        # The next day BIL goes ex-dividend; repeated cycles pay it once.
        next_day = OPEN + timedelta(days=2, hours=0)
        await self.bars(date(2026, 11, 18), up={"SPY"}, dividend_on=date(2026, 11, 18))
        await self.tick(next_day)
        await self.tick(next_day + timedelta(seconds=30))
        async with self.factory() as session:
            paid = list(await session.scalars(select(CashLedgerEntry).where(CashLedgerEntry.entry_type == "dividend")))
            bills = await session.scalar(select(PaperOrder).where(PaperOrder.ticker == "BIL"))
            self.assertEqual([p.amount for p in paid], [(D("0.3") * bills.quantity).quantize(D("0.01"))])
            credited = list(await session.scalars(select(RetailTransaction).where(RetailTransaction.entry_type == "DIVIDEND")))
            self.assertEqual(len(credited), 1)
            report = await build_attribution_report(session, self.user)
            self.assertEqual(report.summary.net_external_flow, D("1000000"))
            self.assertEqual(report.summary.reconciliation_gap, D("0"))

        # December: SPY has lost its trend, QQQ, EFA and GLD have gained theirs.
        december = datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc)
        await self.bars(date(2026, 11, 30), up={"QQQ", "EFA", "GLD"})
        for step in range(5):
            await self.tick(december + timedelta(seconds=30 * step))
        expected = {"QQQ", "EFA", "GLD", "BIL"}
        self.assertEqual(await self.open_positions(), (expected, expected))
        async with self.factory() as session:
            closed = {o.ticker: o.exit_reason for o in await session.scalars(select(PaperOrder).where(PaperOrder.status == "closed"))}
            self.assertEqual(closed, {"SPY": "monthly_trend_exit", "BIL": "bills_resized_for_core"})
            self.assertEqual(await session.scalar(select(func.count()).select_from(RetailPosition).where(RetailPosition.quantity > 0)), 4)

    async def test_an_incomplete_history_keeps_holdings_and_says_so(self):
        from sqlalchemy import delete
        async with self.factory() as session:
            await start_run(session, self.user.id, PaperStart(), now=OPEN - timedelta(minutes=5))
        await self.tick(OPEN)
        await self.tick(OPEN + timedelta(seconds=30))
        async with self.factory() as session:
            await session.execute(delete(MarketPriceBar).where(MarketPriceBar.instrument_id == self.ids[CORE_ETFS[1]]))
            await session.commit()
        live._history_cache.clear()
        await self.tick(OPEN + timedelta(seconds=60))
        self.assertEqual(await self.open_positions(), ({"SPY", "BIL"}, {"SPY", "BIL"}))
        async with self.factory() as session:
            run = await session.scalar(select(PaperFundRun))
            account = await session.get(RetailAccount, self.account_id)
            for blockers in (run.blockers, account.automation_blockers):
                self.assertTrue(any("complete ETF history" in b for b in blockers), blockers)

    async def test_retention_removes_old_observations_and_keeps_the_trading_record(self):
        async with self.factory() as session:
            await start_run(session, self.user.id, PaperStart(), now=OPEN - timedelta(minutes=5))
            run_id = await session.scalar(select(PaperFundRun.id))
            old, new = OPEN - timedelta(days=10), OPEN - timedelta(hours=1)
            for at in (old, new):
                radar = RadarRun(started_at=at, finished_at=at, status="completed")
                session.add(radar)
                await session.flush()
                session.add(RadarSnapshot(run_id=radar.id, ticker="OLD", name="Old", jurisdiction="US", currency="USD", asset_class="equity", source="fmp", as_of=at))
                session.add(PaperCycleEvent(run_id=run_id, recorded_at=at, decisions=[], transitions=[], blockers=[]))
            session.add(PaperCycleEvent(run_id=run_id, recorded_at=old, decisions=[], transitions=[{"to": "open"}], blockers=[]))
            unused = Instrument(ticker="OLD", name="Old", asset_class="equity", currency="USD")
            session.add(unused)
            await session.flush()
            session.add(MarketPriceBar(instrument_id=unused.id, bar_date=date(2026, 11, 2), source="tiingo", close_price=D("5"), currency="USD", raw_payload={}))
            for ticker, seen in (("OLD", old), ("SPY", old), ("NEW", new)):
                session.add(RadarHistoryPreparation(ticker=ticker, last_seen_at=seen, next_attempt_at=seen, status="ready", failure_count=0, bar_count=0))
            await session.commit()
            removed = await prune(session, now=OPEN)
            self.assertEqual((removed["radar_runs"], removed["cycle_events"], removed["price_bars"]), (1, 1, 1))
            self.assertEqual(await session.scalar(select(func.count()).select_from(RadarSnapshot)), 1)
            self.assertEqual(await session.scalar(select(func.count()).select_from(PaperCycleEvent)), 2)
            self.assertEqual(await session.scalar(select(func.count()).select_from(MarketPriceBar)), 1800)
