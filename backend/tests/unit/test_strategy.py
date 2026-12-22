"""The monthly ETF rule, and how both accounts size, fill and exit its orders."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import app.main  # noqa: F401  # application import order
from app.services.invest import automation as invest
from app.services.paper_fund.engine import _queue_allocation, aggregate_risk, process_orders, size_strategy_order
from app.services.paper_fund.history import _select_batch
from app.services.paper_fund.risk import entry_risk
from app.services.risk.policy import profile_policy
from app.services.strategy import live
from app.services.strategy.core import (
    BILLS_ETF, CORE_ETFS, Allocation, allocate, decision_date, exit_reason, signal_id, split_suspected,
)

NOW = datetime(2026, 12, 22, 15, 0, tzinfo=timezone.utc)
ALLOCATION = Allocation(date(2026, 11, 30), {"SPY": 7.5, "BIL": 71.0},
                        {"SPY": {"close": 100.0, "average_200d": 90.0, "momentum": 0.1, "above_trend": True}})


def sessions(count=300, end=date(2026, 12, 21)):
    days, day = [], end
    while len(days) < count:
        if day.weekday() < 5:
            days.append(day)
        day -= timedelta(days=1)
    return days[::-1]


def series(slope, **kwargs):
    return [(day, 100 + slope * n) for n, day in enumerate(sessions(**kwargs))]


def rising(*tickers):
    return {t: series(0.1 + 0.01 * n if t in tickers else -0.1) for n, t in enumerate(CORE_ETFS)}


def quote(price="100", at=NOW, previous="100"):
    return NS(price=D(price), currency="USD", source="tiingo_reference", as_of=at, is_stale=False,
              previous_close=D(previous), raw_payload={"timestamp": at.isoformat(), "tngoLast": price})


def make_run(cash="1000000", profile="medium", **changes):
    values = dict(id=uuid4(), policy=profile_policy(profile), portfolio_id=uuid4(), cash_balance=D(cash), starting_cash=D("1000000"),
                  high_water_equity=D("1000000"), max_drawdown_pct=D("0"), risk_state={}, status="running",
                  ends_at=NOW + timedelta(days=3650), halt_reason=None)
    values.update(changes)
    return NS(**values)


def held(ticker="SPY", sleeve="core", weight=7.5, **changes):
    values = dict(id=uuid4(), instrument_id=uuid4(), ticker=ticker, name=ticker, sector=ticker, asset_class="etf", status="open", quantity=700,
                  limit_price=D("100.30"), stop_price=D("75.22"), target_price=D("1003"), entry_fee=D("0"), exit_fee=D("0"),
                  realized_pnl=D("0"), entry_price=D("100"), exit_price=None, mark_price=D("100"), mark_as_of=NOW - timedelta(minutes=1),
                  entry_quote_at=NOW - timedelta(days=5), submitted_at=NOW - timedelta(days=5), opened_at=NOW - timedelta(days=5),
                  closed_at=None, expires_at=NOW + timedelta(hours=5), exit_reason=None, signal_id=None, reserved_cash=D("0"),
                  available_quantity=None, evidence={"sleeve": sleeve, "target_weight_pct": weight, "asset_class": "etf"})
    values.update(changes)
    return NS(**values)


class RuleTests(TestCase):
    def test_decision_uses_the_last_session_of_the_previous_month(self):
        self.assertEqual(decision_date(sessions(), date(2026, 12, 22)), date(2026, 11, 30))
        self.assertEqual(decision_date(sessions(), date(2026, 12, 1)), date(2026, 11, 30))

    def test_only_etfs_above_trend_are_held_and_bills_take_the_empty_slots(self):
        result = allocate(rising("SPY"), date(2026, 12, 22), core_pct=22.5, bills_pct=56)
        self.assertEqual(result.weights, {"SPY": 7.5, "BIL": 71.0})

    def test_at_most_three_of_the_strongest_are_held(self):
        result = allocate(rising(*CORE_ETFS), date(2026, 12, 22), core_pct=30, bills_pct=40)
        self.assertEqual(result.weights, {"GLD": 10, "IEF": 10, "EFA": 10, "BIL": 40})

    def test_prices_after_the_decision_date_change_nothing(self):
        history = rising("SPY")
        before = allocate(history, date(2026, 12, 22), core_pct=30, bills_pct=40)
        history["SPY"] = [(d, 1.0 if d.month == 12 and d.year == 2026 else c) for d, c in history["SPY"]]
        self.assertEqual(before, allocate(history, date(2026, 12, 22), core_pct=30, bills_pct=40))

    def test_missing_short_or_invalid_history_makes_no_decision(self):
        for broken in ([], series(1, count=200), [(d, float("nan")) for d in sessions()],
                       [row for row in series(1) if row[0] != date(2026, 11, 30)]):
            self.assertIsNone(allocate({**rising("SPY"), "GLD": broken}, date(2026, 12, 22), core_pct=30, bills_pct=40))

    def test_bills_are_resized_only_when_a_core_slot_needs_the_cash(self):
        self.assertIsNone(exit_reason("BIL", 71, ALLOCATION))
        self.assertIsNone(exit_reason("BIL", 56, ALLOCATION))
        self.assertEqual(exit_reason("BIL", 78.5, ALLOCATION), "bills_resized_for_core")
        self.assertEqual(exit_reason("QQQ", 7.5, ALLOCATION), "monthly_trend_exit")
        self.assertIsNone(exit_reason("SPY", 7.5, ALLOCATION))

    def test_one_attempt_id_per_ticker_and_day(self):
        self.assertEqual(signal_id("SPY", ALLOCATION.decided_on, NOW.date()), signal_id("SPY", ALLOCATION.decided_on, NOW.date()))
        self.assertNotEqual(signal_id("SPY", ALLOCATION.decided_on, NOW.date()), signal_id("SPY", ALLOCATION.decided_on, date(2026, 12, 23)))

    def test_every_profile_fits_its_own_stress_cash_and_etf_limits(self):
        for profile in ("low", "medium", "high"):
            policy = profile_policy(profile)
            self.assertLess(policy["core_pct"] * 0.20, policy["max_stress_loss_pct"])
            self.assertLessEqual(policy["core_pct"] / 3, policy["max_etf_position_pct"])
            self.assertLessEqual(policy["core_pct"] + policy["bills_pct"] + policy["cash_reserve_pct"], 100)

    def test_strategy_history_is_prepared_first_and_together(self):
        rows = [NS(ticker=t, last_attempt_at=None) for t in ("AAA", "SPY", "BIL", "ZZZ")]
        self.assertEqual([r.ticker for r in _select_batch(rows, {"AAA"})], ["SPY", "BIL"])


class CapitalTests(IsolatedAsyncioTestCase):
    def test_size_reaches_the_target_weight_and_keeps_the_reserve(self):
        run = make_run()
        quantity, limit, stop, target = size_strategy_order(run, [], D("100"), 71)
        self.assertEqual(limit, D("100.30"))
        self.assertTrue(705000 < quantity * limit <= 710000)
        self.assertTrue(stop < limit < target)
        self.assertLessEqual(size_strategy_order(run, [], D("100"), 95)[0] * limit, D("800000"))

    def test_a_core_exit_sells_on_the_monthly_decision(self):
        run, order = make_run(cash="930000"), held()
        run._strategy_exits = {order.id: "monthly_trend_exit"}
        process_orders(run, [order], {order.instrument_id: quote()}, NOW)
        self.assertEqual((order.status, order.exit_reason), ("closed", "monthly_trend_exit"))

    def test_without_a_decision_the_holding_is_kept(self):
        run, order = make_run(cash="930000"), held()
        process_orders(run, [order], {order.instrument_id: quote("92")}, NOW)
        self.assertEqual(order.status, "open")

    def test_manual_mode_ignores_the_monthly_exit(self):
        run, order = make_run(cash="930000"), held()
        run._strategy_exits = {order.id: "monthly_trend_exit"}
        process_orders(run, [order], {order.instrument_id: quote()}, NOW, automatic_execution=False)
        self.assertEqual(order.status, "open")

    def test_a_split_price_never_triggers_the_stop_or_a_halt(self):
        run, order = make_run(cash="930000"), held()
        blockers = process_orders(run, [order], {order.instrument_id: quote("50")}, NOW)
        self.assertEqual((order.status, run.status, order.mark_price), ("open", "running", D("100")))
        self.assertTrue(any("share split" in b for b in blockers))
        self.assertFalse(split_suspected(order, D("75")))

    def test_a_large_bills_order_fills_but_a_large_core_order_does_not(self):
        for sleeve, expected in (("bills", "open"), ("core", "cancelled")):
            run = make_run()
            order = held(sleeve=sleeve, status="pending", quantity=7000, entry_price=None, mark_price=None, mark_as_of=None,
                         entry_quote_at=None, submitted_at=NOW - timedelta(minutes=1), opened_at=None)
            process_orders(run, [order], {order.instrument_id: quote()}, NOW)
            self.assertEqual(order.status, expected)

    def test_core_holdings_do_not_consume_the_per_trade_stop_budget(self):
        self.assertEqual(aggregate_risk(make_run(), [held()]), D("0"))

    async def _queue(self, run, orders, instruments, quotes):
        session = NS(scalars=AsyncMock(return_value=quotes), add=lambda order: None)
        blockers, decisions = [], []
        await _queue_allocation(session, run, orders, NOW, blockers, ALLOCATION, instruments,
                                entry_check=lambda order: {"approved": True, "reasons": []}, decisions=decisions)
        return blockers, decisions

    async def test_queue_places_core_then_bills_once(self):
        instruments = {i.id: i for i in (NS(id=uuid4(), ticker=t, name=t, sector=t, asset_class="etf") for t in ("BIL", "SPY"))}
        quotes = [NS(**{**vars(quote()), "instrument_id": key}) for key in instruments]
        run, orders = make_run(), []
        await self._queue(run, orders, instruments, quotes)
        self.assertEqual([o.ticker for o in orders], ["SPY", "BIL"])
        self.assertEqual([o.evidence["sleeve"] for o in orders], ["core", "bills"])
        await self._queue(run, orders, instruments, quotes)
        self.assertEqual(len(orders), 2)
        orders[0].status = "expired"
        blockers, _ = await self._queue(run, orders, instruments, quotes)
        self.assertEqual(len(orders), 2)
        self.assertTrue(any("next trading day" in b for b in blockers))

    def test_the_planned_portfolio_passes_the_account_risk_check(self):
        for profile in ("medium", "high"):
            run = make_run(profile=profile)
            tickers = ("SPY", "QQQ", "EFA", "BIL")
            instruments, histories, orders = {}, {}, []
            for n, ticker in enumerate(tickers):
                item = NS(id=uuid4(), ticker=ticker, name=ticker, sector=ticker, asset_class="etf")
                instruments[item.id] = item
                wobble = 0 if ticker == "BIL" else 0.01
                histories[ticker] = [NS(bar_date=day, adjusted_close_price=D(str(100 * (1 + wobble * ((k * (n + 3)) % 5 - 2) / 2))),
                                        close_price=D("100"), volume=50_000_000, raw_payload={}) for k, day in enumerate(sessions())]
                weight = run.policy["bills_pct"] if ticker == "BIL" else run.policy["core_pct"] / 3
                quantity, limit, stop, target = size_strategy_order(run, orders, D("100"), weight)
                order = held(ticker=ticker, sleeve="bills" if ticker == "BIL" else "core", weight=weight, status="pending", quantity=quantity,
                             limit_price=limit, stop_price=stop, target_price=target, instrument_id=item.id, entry_price=None, mark_price=None)
                decision = entry_risk(run, orders, order, instruments, histories, NOW)
                self.assertTrue(decision["approved"], (profile, ticker, decision["reasons"]))
                orders.append(order)


class InvestTests(TestCase):
    def book(self, cash="930000", **changes):
        values = dict(cash=D(cash), reserved_cash=D("0"), realized_pnl=D("0"), high_water_equity=D("1000000"), max_drawdown_pct=D("0"),
                      trading_mode="automatic", automation_status="running", halt_reason=None, marks_reliable=True)
        return invest.Book(**{**values, **changes})

    def test_exit_follows_the_monthly_decision_only_in_automatic(self):
        for mode, expected in (("automatic", "closed"), ("manual", "open")):
            plan = held()
            invest.advance(self.book(trading_mode=mode), [plan], {plan.instrument_id: quote()}, [], NOW,
                           strategy_exits={plan.id: "monthly_trend_exit"})
            self.assertEqual(plan.status, expected)

    def test_bills_fill_above_the_etf_cap_and_core_does_not(self):
        for sleeve, expected in (("bills", "open"), ("core", "cancelled")):
            plan = held(sleeve=sleeve, status="pending", quantity=D("7000"), entry_price=None, mark_price=None, mark_as_of=None,
                        entry_quote_at=None, submitted_at=NOW - timedelta(minutes=1), opened_at=None, reserved_cash=D("702451.05"))
            book = self.book(cash="1000000", reserved_cash=D("702451.05"))
            invest.advance(book, [plan], {plan.instrument_id: quote()}, [], NOW)
            self.assertEqual(plan.status, expected)
            self.assertEqual(book.reserved_cash, D("0"))

    def test_an_open_loss_today_counts_toward_the_daily_limit(self):
        plan = held(quantity=D("3000"))
        self.assertTrue(invest._daily_loss([plan], D("1000000"), NOW, {plan.instrument_id: quote("89")}))
        self.assertFalse(invest._daily_loss([plan], D("1000000"), NOW, {plan.instrument_id: quote("99")}))

    def test_a_split_price_keeps_the_plan_open(self):
        plan = held()
        blockers = invest.advance(self.book(), [plan], {plan.instrument_id: quote("50")}, [], NOW)
        self.assertEqual(plan.status, "open")
        self.assertTrue(any("share split" in b for b in blockers))


class DividendTests(IsolatedAsyncioTestCase):
    async def test_only_shares_held_through_the_ex_date_open_are_paid(self):
        owned, late, sold = held("BIL", "bills"), held("BIL", "bills"), held("BIL", "bills")
        late.opened_at = datetime(2026, 12, 21, 15, tzinfo=timezone.utc)
        sold.status, sold.closed_at = "closed", datetime(2026, 12, 18, 15, tzinfo=timezone.utc)
        for order in (late, sold):
            order.instrument_id = owned.instrument_id
        rows = [(owned.instrument_id, date(2026, 12, 21), 0.3), (owned.instrument_id, date(2026, 12, 18), 0)]
        due = await live._dividends_due(NS(execute=AsyncMock(return_value=rows)), [owned, late, sold], NOW)
        self.assertEqual([(o.id, day, amount) for o, day, amount in due], [(owned.id, date(2026, 12, 21), D("0.3"))])

    async def test_history_is_cached_only_when_every_ticker_loaded(self):
        live._history_cache.clear()
        self.addCleanup(live._history_cache.clear)
        with patch("app.services.risk.risk_centre._load_price_histories", AsyncMock(return_value={"SPY": [1]})) as load:
            await live.load_histories(None, ["SPY", "BIL"], NOW.date())
            await live.load_histories(None, ["SPY", "BIL"], NOW.date())
            self.assertEqual(load.await_count, 2)
            load.return_value = {"SPY": [1], "BIL": [1]}
            await live.load_histories(None, ["SPY", "BIL"], NOW.date())
            await live.load_histories(None, ["SPY", "BIL"], NOW.date())
            self.assertEqual(load.await_count, 3)
