"""Real database regressions for Invest's shared manual/automatic account."""
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from unittest import IsolatedAsyncioTestCase, skipUnless
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.schema import CreateSchema, DropSchema

import app.main  # noqa: F401
from app.core.auth import AuthenticatedUser
from app.models import Base, RetailAccount, RetailOrder, RetailPosition, RetailTransaction, Instrument, InstrumentQuote, InvestManagedOrder
from app.services.invest.automation import cycle_account, set_trading_mode, disarm_for_reset
from app.services.invest.limits import advance_resting_orders, reserve_for
from app.services.brokerage.paper import PaperBrokerProvider
from app.services.brokerage.protocol import CashRequest, BrokerValidationError

NOW = datetime(2026, 11, 25, 16, tzinfo=timezone.utc)
URL = os.environ.get('HF_TEST_DATABASE_URL')


@skipUnless(URL, 'Requires a disposable PostgreSQL database.')
class InvestAccountingTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.schema = 'invest_audit_' + uuid4().hex
        self.engine = create_async_engine(URL, connect_args={'server_settings': {'search_path': self.schema}})
        async with self.engine.begin() as conn:
            await conn.execute(CreateSchema(self.schema))
            await conn.run_sync(Base.metadata.create_all)
        self.factory = async_sessionmaker(self.engine, expire_on_commit=False, autoflush=False)
        self.session = self.factory()
        self.account = RetailAccount(user_id=uuid4().hex, account_number=uuid4().hex,
            broker_account_id=uuid4().hex, cash_balance=D('10000'), high_water_equity=D('10000'))
        self.instrument = Instrument(ticker='TEST', name='Test', currency='USD', asset_class='equity', sector='Technology')
        self.session.add_all([self.account, self.instrument])
        await self.session.flush()
        self.session.add(InstrumentQuote(instrument_id=self.instrument.id, price=D('100'), currency='USD',
            source='fmp', as_of=NOW, previous_close=D('95'), is_stale=False,
            raw_payload={'timestamp': int(NOW.timestamp())}))
        await self.session.commit()

    async def asyncTearDown(self):
        await self.session.close()
        async with self.engine.begin() as conn:
            await conn.execute(DropSchema(self.schema, cascade=True))
        await self.engine.dispose()

    async def limit(self, side='BUY', quantity='1', price='100.10'):
        order = RetailOrder(user_id=self.account.user_id, account_id=self.account.id,
            instrument_id=self.instrument.id, side=side, order_type='limit', quantity=D(quantity),
            limit_price=D(price), status='PENDING', submitted_at=NOW-timedelta(minutes=1),
            expires_at=NOW+timedelta(hours=1), broker_provider='PAPER', broker_order_id=uuid4().hex)
        self.session.add(order)
        if side == 'BUY':
            self.account.reserved_cash += reserve_for(D(price), D(quantity))
        else:
            position = await self.session.scalar(select(RetailPosition))
            position.reserved_quantity += D(quantity)
        await self.session.commit()
        return order

    async def position(self, quantity='4'):
        row = RetailPosition(account_id=self.account.id, instrument_id=self.instrument.id,
            quantity=D(quantity), average_cost=D('100'), cost_basis=D(quantity)*100)
        self.session.add(row)
        await self.session.commit()
        return row

    async def plan(self, status='pending'):
        row = InvestManagedOrder(account_id=self.account.id, instrument_id=self.instrument.id,
            ticker='TEST', name='Test', asset_class='equity', sector='Technology', status=status,
            quantity=D('4'), limit_price=D('100.10'), stop_price=D('99'), target_price=D('106'),
            reserved_cash=D('400.60') if status == 'pending' else D('0'),
            entry_price=D('100') if status == 'open' else None,
            opened_at=NOW-timedelta(minutes=2) if status == 'open' else None,
            entry_quote_at=NOW-timedelta(minutes=2) if status == 'open' else None,
            submitted_at=NOW-timedelta(minutes=2), expires_at=NOW+timedelta(minutes=10), thesis='test')
        self.session.add(row)
        self.account.reserved_cash += row.reserved_cash
        await self.session.commit()
        return row

    async def test_two_limits_fill_once_into_one_position(self):
        first, second = await self.limit(), await self.limit()
        await cycle_account(self.session, self.account.id, now=NOW)
        await cycle_account(self.session, self.account.id, now=NOW)
        positions = list(await self.session.scalars(select(RetailPosition)))
        self.assertEqual(len(positions), 1)
        self.assertEqual(positions[0].quantity, D('2'))
        self.assertEqual(positions[0].cost_basis, D('200.32'))
        self.assertEqual(self.account.cash_balance, D('9799.68'))
        self.assertEqual(self.account.reserved_cash, 0)
        self.assertEqual((first.status, second.status), ('FILLED', 'FILLED'))
        self.assertEqual(await self.session.scalar(select(func.count()).select_from(RetailTransaction)), 2)

    async def test_existing_position_fill_survives_cycle_refresh(self):
        position = await self.position()
        await self.limit()
        await cycle_account(self.session, self.account.id, now=NOW)
        await self.session.refresh(position)
        self.assertEqual(position.quantity, D('5'))
        self.assertEqual(position.cost_basis, D('500.16'))

    async def test_pending_sell_reserves_shares_not_cash(self):
        position = await self.position()
        await self.limit('SELL', '2', '110')
        await cycle_account(self.session, self.account.id, now=NOW)
        self.assertEqual(self.account.reserved_cash, 0)
        self.assertEqual(position.reserved_quantity, 2)

    async def test_manual_toggle_keeps_manual_buy_reservations(self):
        manual = await self.limit(price='90')
        managed = await self.plan()
        with patch('app.services.invest.accounts.get_or_create_account', AsyncMock(return_value=self.account)):
            await set_trading_mode(self.session, None, 'manual')
        self.assertEqual(managed.status, 'cancelled')
        self.assertEqual(manual.status, 'PENDING')
        self.assertEqual(self.account.reserved_cash, reserve_for(D('90'), D('1')))

    async def test_automatic_stop_cancels_competing_sell(self):
        await self.position()
        managed = await self.plan('open')
        manual = await self.limit('SELL', '4', '110')
        quote = await self.session.scalar(select(InstrumentQuote))
        quote.price = D('98')
        await self.session.commit()
        await cycle_account(self.session, self.account.id, now=NOW)
        self.assertEqual(managed.status, 'closed')
        self.assertEqual(manual.status, 'CANCELLED')
        self.assertEqual(await self.session.scalar(select(func.count()).select_from(RetailPosition)), 0)
        self.assertEqual(self.account.reserved_cash, 0)
        self.assertEqual(self.account.cash_balance, D('10391.40'))

    async def test_reset_disarms_resting_orders_before_broker_reload(self):
        order = await self.limit(price='90')
        await self.plan()
        await disarm_for_reset(self.session, self.account)
        await PaperBrokerProvider(self.session).reset_account(self.account.broker_account_id, D('10000'))
        await self.session.commit()
        await cycle_account(self.session, self.account.id, now=NOW)
        self.assertEqual(order.status, 'CANCELLED')
        self.assertEqual(self.account.reserved_cash, 0)
        self.assertEqual(self.account.trading_mode, 'manual')

    async def test_withdrawal_protects_reserved_cash_and_replay(self):
        await self.limit(quantity='90')
        broker = PaperBrokerProvider(self.session)
        with self.assertRaises(BrokerValidationError):
            await broker.withdraw(self.account.broker_account_id, CashRequest(amount=D('1000')))
        request = CashRequest(amount=D('100'), idempotency_key='withdraw-once')
        await broker.withdraw(self.account.broker_account_id, request)
        await broker.withdraw(self.account.broker_account_id, request)
        self.assertEqual(self.account.cash_balance, D('9900'))
        self.assertEqual(self.account.high_water_equity, D('9900'))


    async def test_closed_profit_percentage_uses_account_capital(self):
        from app.services.invest.accounts import get_home
        self.account.cash_balance = D('10075')
        self.account.realized_pnl = D('75')
        await self.session.commit()
        with patch('app.services.invest.accounts._home_headlines', AsyncMock(return_value=[])), \
             patch('app.services.invest.accounts.get_home_quick_actions', AsyncMock(return_value=[])):
            home = await get_home(self.session, AuthenticatedUser(self.account.user_id, None))
            async with self.factory() as writer:
                # A slow dashboard must not block execution while it is reading the ledger.
                self.assertIsNotNone(await writer.scalar(select(RetailAccount)
                    .where(RetailAccount.id == self.account.id).with_for_update(nowait=True)))
        self.assertEqual(home.total_return, D('75'))
        self.assertEqual(home.total_return_pct, D('0.75'))

    async def test_worker_health_includes_missing_and_recovered_invest_worker(self):
        from app.models import WorkerHeartbeat
        from app.services.paper_fund.health import worker_health, DEADLINES
        for name in DEADLINES:
            if name != 'invest':
                self.session.add(WorkerHeartbeat(name=name, started_at=NOW, completed_at=NOW))
        await self.session.commit()
        statuses = {row['name']: row['status'] for row in await worker_health(self.session, NOW)}
        self.assertEqual(statuses['invest'], 'unavailable')
        self.session.add(WorkerHeartbeat(name='invest', started_at=NOW, completed_at=NOW))
        await self.session.commit()
        self.assertTrue(all(row['status'] == 'healthy' for row in await worker_health(self.session, NOW)))

    async def test_fill_cannot_spend_another_orders_reservation(self):
        order = await self.limit()
        self.account.cash_balance = D('150')
        self.account.reserved_cash += D('75')
        await self.session.commit()
        await advance_resting_orders(self.session, self.account, NOW)
        self.assertEqual(order.status, 'CANCELLED')
        self.assertEqual(self.account.cash_balance, D('150'))
        self.assertEqual(self.account.reserved_cash, D('75'))


    async def test_cycle_repairs_legacy_missing_cash_reserve(self):
        order = await self.limit()
        self.account.reserved_cash = D('0')
        await self.session.commit()
        await cycle_account(self.session, self.account.id, now=NOW)
        self.assertEqual(order.status, 'FILLED')
        self.assertEqual(self.account.reserved_cash, 0)
        self.assertEqual(self.account.cash_balance, D('9899.84'))

    async def test_concurrent_cycles_book_one_fill(self):
        import asyncio
        order = await self.limit()
        async def run():
            async with self.factory() as session:
                await cycle_account(session, self.account.id, now=NOW)
        await asyncio.gather(run(), run())
        await self.session.refresh(self.account)
        await self.session.refresh(order)
        self.assertEqual(order.status, 'FILLED')
        self.assertEqual(self.account.cash_balance, D('9899.84'))
        self.assertEqual(await self.session.scalar(select(func.count()).select_from(RetailTransaction)), 1)

    async def test_manual_invest_holdings_are_in_history_preparation(self):
        from app.services.paper_fund.history import _eligible
        await self.position()
        eligible, held = await _eligible(self.session, NOW)
        self.assertIn('TEST', eligible)
        self.assertIn('TEST', held)
