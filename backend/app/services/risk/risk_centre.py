import logging
from dataclasses import dataclass
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from math import sqrt
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth import AuthenticatedUser
from app.api.schemas.operating_core import InstrumentCreate
from app.api.schemas.risk_centre import (
    CorrelationPairResponse,
    PreTradeRiskCheckCreate,
    PreTradeRiskCheckResponse,
    RiskCentreOverviewResponse,
    RiskExposureBucketResponse,
    RiskMeasurementResponse,
    RiskPolicyLimitResponse,
    RiskPolicyResponse,
    RiskPositionResponse,
    RiskSnapshotCaptureResponse,
    RiskSnapshotResponse,
    StressScenarioCreate,
    StressTestResultResponse,
)
from app.models import (
    CashLedgerEntry,
    Instrument,
    MarketPriceBar,
    Portfolio,
    PortfolioRiskSnapshot,
    PreTradeRiskCheck,
    Position,
    PositionRiskSnapshot,
    RiskMeasurement,
    RiskPolicyVersion,
    StressScenario,
    StressTestResult,
)
from app.services.administration.system_log import record_system_log
from app.services.market_data.fx_convert import amount_in_base, convert_to_usd
from app.services.market_data.fx_refresh import load_fx_rates, refresh_fx_rates
from app.services.portfolio.calculations import money, percent
from app.services.portfolio.operating_core import cash_balance_in_base, get_or_create_default_portfolio
from app.services.risk.policy import CASH_LIKE_TICKERS

logger = logging.getLogger(__name__)

RISK_POLICY_NAME = "Pease Capital Phase One Risk Policy"
RISK_POLICY_VERSION = "2026.10.3"
MIN_HISTORY_RETURNS = 60
ReturnPeriod = tuple[date, date]
BENCHMARK_TICKER = "SPY"

RISK_HIERARCHY = [
    "normal",
    "warning",
    "reduce",
    "suspend",
    "defensive",
    "halt",
]

REQUIRED_DATA_LIMIT_KEYS = {
    "max_portfolio_volatility_pct",
    "max_var_95_pct",
    "max_expected_shortfall_95_pct",
    "max_liquidity_days",
}

DEFAULT_POLICY_LIMITS = [
    {
        "key": "max_single_equity_position_pct",
        "label": "Maximum single-equity position",
        "threshold_value": "5",
        "unit": "percent",
        "scope": "position",
        "severity": "warning",
        "direction": "lte",
        "description": "No single equity should exceed 5% of NAV without review.",
    },
    {
        "key": "max_etf_position_pct",
        "label": "Maximum ETF position",
        "threshold_value": "25",
        "unit": "percent",
        "scope": "position",
        "severity": "warning",
        "direction": "lte",
        "description": "ETF exposure can be larger, but still capped in phase one.",
    },
    {
        "key": "max_sector_exposure_pct",
        "label": "Maximum sector exposure",
        "threshold_value": "30",
        "unit": "percent",
        "scope": "portfolio",
        "severity": "reduce",
        "direction": "lte",
        "description": "Sector concentration above 30% requires reduction or explicit approval.",
    },
    {
        "key": "min_cash_allocation_pct",
        "label": "Minimum cash allocation",
        "threshold_value": "15",
        "unit": "percent",
        "scope": "portfolio",
        "severity": "warning",
        "direction": "gte",
        "description": "The initial mandate keeps at least 15% cash available.",
    },
    {
        "key": "max_gross_exposure_pct",
        "label": "Maximum gross exposure",
        "threshold_value": "100",
        "unit": "percent",
        "scope": "portfolio",
        "severity": "halt",
        "direction": "lte",
        "description": "Phase one does not allow leverage.",
    },
    {
        "key": "max_top5_concentration_pct",
        "label": "Maximum top-5 concentration",
        "threshold_value": "60",
        "unit": "percent",
        "scope": "portfolio",
        "severity": "reduce",
        "direction": "lte",
        "description": "The top five positions should not dominate the fund.",
    },
    {
        "key": "max_portfolio_volatility_pct",
        "label": "Maximum annualized volatility",
        "threshold_value": "30",
        "unit": "percent",
        "scope": "portfolio",
        "severity": "warning",
        "direction": "lte",
        "description": "Volatility above 30% is outside the phase-one comfort band.",
    },
    {
        "key": "max_var_95_pct",
        "label": "Maximum 95% daily VaR",
        "threshold_value": "4",
        "unit": "percent",
        "scope": "portfolio",
        "severity": "reduce",
        "direction": "lte_abs",
        "description": "Historical 95% one-day VaR should stay below 4% of NAV.",
    },
    {
        "key": "max_expected_shortfall_95_pct",
        "label": "Maximum 95% expected shortfall",
        "threshold_value": "6",
        "unit": "percent",
        "scope": "portfolio",
        "severity": "reduce",
        "direction": "lte_abs",
        "description": "Average tail loss should stay below 6% of NAV.",
    },
    {
        "key": "max_liquidity_days",
        "label": "Maximum liquidity days",
        "threshold_value": "5",
        "unit": "days",
        "scope": "position",
        "severity": "warning",
        "direction": "lte",
        "description": "Largest estimated liquidation window should stay under five days.",
    },
]


@dataclass(frozen=True)
class RiskPosition:
    instrument_id: object | None
    ticker: str
    name: str
    asset_class: str
    sector: str | None
    quantity: Decimal
    average_cost: Decimal
    market_value: Decimal
    unrealized_pnl: Decimal

    @property
    def exposure_value(self) -> Decimal:
        return abs(self.market_value)


@dataclass(frozen=True)
class PortfolioRiskState:
    portfolio_id: object
    portfolio_name: str
    calculated_at: datetime
    as_of_date: date
    nav: Decimal
    cash_balance: Decimal
    invested_value: Decimal
    positions: list[RiskPosition]
    base_currency: str = "USD"
    effective_policy: dict | None = None


@dataclass(frozen=True)
class PositionMarketStats:
    volatility_pct: Decimal | None = None
    beta_to_benchmark: Decimal | None = None
    liquidity_days: Decimal | None = None


@dataclass(frozen=True)
class PortfolioMarketStats:
    portfolio_volatility_pct: Decimal | None = None
    beta_to_benchmark: Decimal | None = None
    max_drawdown_pct: Decimal | None = None
    var_95_pct: Decimal | None = None
    expected_shortfall_95_pct: Decimal | None = None
    liquidity_days: Decimal | None = None
    position_stats: dict[str, PositionMarketStats] | None = None
    correlation_pairs: list[CorrelationPairResponse] | None = None
    notes: list[str] | None = None


async def build_risk_centre_overview(
    session: AsyncSession,
    user: AuthenticatedUser,
) -> RiskCentreOverviewResponse:
    state, price_histories = await _load_current_state(session, user)
    return build_risk_overview_from_state(state, price_histories)


async def capture_risk_snapshot(
    session: AsyncSession,
    user: AuthenticatedUser,
) -> RiskSnapshotCaptureResponse:
    state, price_histories = await _load_current_state(session, user)
    overview = build_risk_overview_from_state(state, price_histories)
    policy_version = await _get_or_create_policy_version(session, state.effective_policy)

    snapshot_record = PortfolioRiskSnapshot(
        portfolio_id=state.portfolio_id,
        risk_policy_version_id=policy_version.id,
        captured_at=overview.snapshot.calculated_at,
        as_of_date=overview.snapshot.as_of_date,
        nav=overview.snapshot.nav,
        cash_balance=overview.snapshot.cash_balance,
        invested_value=overview.snapshot.invested_value,
        gross_exposure_pct=overview.snapshot.gross_exposure_pct,
        net_exposure_pct=overview.snapshot.net_exposure_pct,
        cash_pct=overview.snapshot.cash_pct,
        top_position_pct=overview.snapshot.top_position_pct,
        top5_concentration_pct=overview.snapshot.top5_concentration_pct,
        portfolio_volatility_pct=overview.snapshot.portfolio_volatility_pct,
        beta_to_benchmark=overview.snapshot.beta_to_benchmark,
        max_drawdown_pct=overview.snapshot.max_drawdown_pct,
        var_95_pct=overview.snapshot.var_95_pct,
        expected_shortfall_95_pct=overview.snapshot.expected_shortfall_95_pct,
        liquidity_days=overview.snapshot.liquidity_days,
        risk_level=overview.snapshot.risk_level,
        exposures={
            "asset_class": [
                item.model_dump(mode="json") for item in overview.asset_class_exposure
            ],
            "sector": [
                item.model_dump(mode="json") for item in overview.sector_exposure
            ],
        },
        payload=overview.model_dump(mode="json"),
    )
    session.add(snapshot_record)
    await session.flush()

    for position in overview.positions:
        if position.instrument_id is None:
            continue
        session.add(
            PositionRiskSnapshot(
                portfolio_risk_snapshot_id=snapshot_record.id,
                portfolio_id=state.portfolio_id,
                instrument_id=position.instrument_id,
                ticker=position.ticker,
                name=position.name,
                asset_class=position.asset_class,
                sector=position.sector,
                quantity=position.quantity,
                market_value=position.market_value,
                weight_pct=position.weight_pct,
                volatility_pct=position.volatility_pct,
                beta_to_benchmark=position.beta_to_benchmark,
                liquidity_days=position.liquidity_days,
                payload=position.model_dump(mode="json"),
            )
        )

    for measurement in overview.measurements:
        session.add(
            RiskMeasurement(
                portfolio_id=state.portfolio_id,
                portfolio_risk_snapshot_id=snapshot_record.id,
                measured_at=overview.snapshot.calculated_at,
                measurement_type=measurement.measurement_type,
                name=measurement.name,
                value=measurement.value,
                unit=measurement.unit,
                threshold_value=measurement.threshold_value,
                passed=measurement.passed,
                severity=measurement.severity,
                message=measurement.message,
                payload=measurement.model_dump(mode="json"),
            )
        )

    for stress in overview.stress_tests:
        session.add(
            StressTestResult(
                portfolio_id=state.portfolio_id,
                portfolio_risk_snapshot_id=snapshot_record.id,
                stress_scenario_id=None,
                run_at=overview.snapshot.calculated_at,
                scenario_name=stress.scenario_name,
                nav_before=stress.nav_before,
                nav_after=stress.nav_after,
                nav_impact_pct=stress.nav_impact_pct,
                severity=stress.severity,
                worst_positions={"positions": stress.worst_positions},
                result_payload=stress.model_dump(mode="json"),
            )
        )

    await record_system_log(
        session,
        owner_user_id=user.id,
        category="risk",
        event="risk_snapshot_captured",
        message=f"Risk snapshot captured — {overview.snapshot.risk_level}.",
        context={
            "snapshot_id": str(snapshot_record.id),
            "risk_level": overview.snapshot.risk_level,
            "measurement_count": len(overview.measurements),
        },
    )
    await session.commit()

    logger.info(
        "risk_snapshot_captured",
        extra={
            "portfolio_id": str(state.portfolio_id),
            "owner_user_id": user.id,
            "snapshot_id": str(snapshot_record.id),
            "risk_level": overview.snapshot.risk_level,
            "measurement_count": len(overview.measurements),
        },
    )

    return RiskSnapshotCaptureResponse(
        snapshot_id=snapshot_record.id,
        captured_at=overview.snapshot.calculated_at,
        measurement_count=len(overview.measurements),
        position_count=len(overview.positions),
        stress_result_count=len(overview.stress_tests),
    )


async def run_custom_stress_test(
    session: AsyncSession,
    payload: StressScenarioCreate,
    user: AuthenticatedUser,
) -> StressTestResultResponse:
    state, _ = await _load_current_state(session, user)
    scenario = _custom_scenario_from_payload(payload)
    result = run_stress_scenario(state, scenario)

    scenario_record = StressScenario(
        owner_user_id=user.id,
        name=payload.name,
        scenario_type="custom",
        shocks=_json_payload(scenario),
        is_system=False,
        notes=payload.notes,
    )
    session.add(scenario_record)
    await session.flush()
    session.add(
        StressTestResult(
            portfolio_id=state.portfolio_id,
            portfolio_risk_snapshot_id=None,
            stress_scenario_id=scenario_record.id,
            run_at=datetime.now(timezone.utc),
            scenario_name=result.scenario_name,
            nav_before=result.nav_before,
            nav_after=result.nav_after,
            nav_impact_pct=result.nav_impact_pct,
            severity=result.severity,
            worst_positions={"positions": result.worst_positions},
            result_payload=result.model_dump(mode="json"),
        )
    )
    await record_system_log(
        session,
        owner_user_id=user.id,
        category="risk",
        event="stress_test_completed",
        message=f"Stress test \"{payload.name}\" completed ({result.nav_impact_pct}% NAV impact).",
        context={
            "scenario_name": payload.name,
            "nav_impact_pct": str(result.nav_impact_pct),
        },
    )
    await session.commit()

    logger.info(
        "custom_stress_test_completed",
        extra={
            "portfolio_id": str(state.portfolio_id),
            "owner_user_id": user.id,
            "scenario_name": payload.name,
            "impact_pct": str(result.nav_impact_pct),
        },
    )
    return result


async def check_pre_trade_risk(
    session: AsyncSession,
    payload: PreTradeRiskCheckCreate,
    user: AuthenticatedUser,
) -> PreTradeRiskCheckResponse:
    risk_check = await create_pre_trade_risk_check_record(
        session,
        payload,
        user,
        commit=True,
    )
    return _pre_trade_response_from_record(risk_check)


async def create_pre_trade_risk_check_record(
    session: AsyncSession,
    payload: PreTradeRiskCheckCreate,
    user: AuthenticatedUser,
    *,
    commit: bool = False,
) -> PreTradeRiskCheck:
    state, price_histories = await _load_current_state(session, user)
    fx_rates = await _load_fx_rates_for_pre_trade(session, state, payload)
    pro_forma_state, cash_impact, messages = _apply_trade_to_state(
        state,
        payload,
        fx_rates=fx_rates,
    )
    if payload.side == "buy" and payload.instrument.ticker not in price_histories:
        price_histories.update(await _load_price_histories(session, pro_forma_state.positions, as_of=pro_forma_state.as_of_date))
    overview = build_risk_overview_from_state(pro_forma_state, price_histories)
    failed_checks = [check for check in overview.measurements if not check.passed]
    decision = _pre_trade_decision(
        overview.snapshot.risk_level,
        failed_checks,
        messages,
        overview.stress_tests,
    )
    checked_at = datetime.now(timezone.utc)
    result = PreTradeRiskCheckResponse(
        id=UUID(int=0),
        decision=decision,
        risk_level=overview.snapshot.risk_level,
        cash_impact=cash_impact,
        pro_forma_snapshot=overview.snapshot,
        checks=overview.measurements,
        stress_tests=overview.stress_tests,
        messages=messages,
    )
    record = PreTradeRiskCheck(
        owner_user_id=user.id,
        portfolio_id=state.portfolio_id,
        checked_at=checked_at,
        decision=decision,
        risk_level=overview.snapshot.risk_level,
        cash_impact=cash_impact,
        request_payload=payload.model_dump(mode="json"),
        request_fingerprint=pre_trade_request_fingerprint(payload),
        result_payload=result.model_dump(mode="json"),
        messages=messages,
    )
    session.add(record)
    await session.flush()

    result = result.model_copy(update={"id": record.id})
    record.result_payload = result.model_dump(mode="json")

    await record_system_log(
        session,
        owner_user_id=user.id,
        category="risk",
        event="pre_trade_check",
        message=f"Pre-trade check for {payload.instrument.ticker}: {decision}.",
        context={
            "ticker": payload.instrument.ticker,
            "side": payload.side,
            "decision": decision,
            "risk_level": overview.snapshot.risk_level,
        },
    )
    if commit:
        await session.commit()

    logger.info(
        "pre_trade_risk_checked",
        extra={
            "ticker": payload.instrument.ticker,
            "owner_user_id": user.id,
            "side": payload.side,
            "decision": decision,
            "risk_level": overview.snapshot.risk_level,
            "failed_check_count": len(failed_checks),
        },
    )

    return record


async def load_matching_pre_trade_risk_check(
    session: AsyncSession,
    check_id: UUID,
    payload: PreTradeRiskCheckCreate,
    user: AuthenticatedUser,
) -> PreTradeRiskCheck | None:
    state, _ = await _load_current_state(session, user)
    record = await session.scalar(
        select(PreTradeRiskCheck).where(
            PreTradeRiskCheck.id == check_id,
            PreTradeRiskCheck.owner_user_id == user.id,
            PreTradeRiskCheck.portfolio_id == state.portfolio_id,
        )
    )
    if record is None:
        return None
    if record.request_fingerprint != pre_trade_request_fingerprint(payload):
        return None
    return record


def _pre_trade_response_from_record(
    record: PreTradeRiskCheck,
) -> PreTradeRiskCheckResponse:
    payload = dict(record.result_payload or {})
    payload["id"] = record.id
    return PreTradeRiskCheckResponse.model_validate(payload)


def build_risk_overview_from_state(
    state: PortfolioRiskState,
    price_histories: dict[str, list[MarketPriceBar]] | None = None,
) -> RiskCentreOverviewResponse:
    histories = price_histories or {}
    policy = default_policy_response(state.effective_policy)
    market_stats = compute_portfolio_market_stats(state, histories)
    position_responses = _position_responses(state, market_stats)
    asset_class_exposure = _exposure_buckets(
        state.positions,
        state.nav,
        key_fn=lambda position: position.asset_class,
    )
    sector_exposure = _exposure_buckets(
        state.positions,
        state.nav,
        key_fn=lambda position: position.sector or "Unclassified",
    )
    measurements = evaluate_risk_policy(
        state,
        market_stats,
        asset_class_exposure=asset_class_exposure,
        sector_exposure=sector_exposure,
    )
    risk_level = risk_level_from_measurements(measurements)
    snapshot = _snapshot_response(
        state,
        market_stats,
        risk_level=risk_level,
    )
    stress_tests = [
        run_stress_scenario(state, scenario)
        for scenario in standard_stress_scenarios(state)
    ]
    notes = list(market_stats.notes or [])
    if not state.positions:
        notes.append("No open positions; market risk is cash-only.")

    return RiskCentreOverviewResponse(
        snapshot=snapshot,
        policy=policy,
        positions=position_responses,
        measurements=measurements,
        stress_tests=stress_tests,
        correlation_pairs=market_stats.correlation_pairs or [],
        asset_class_exposure=asset_class_exposure,
        sector_exposure=sector_exposure,
        notes=notes,
    )


def compute_portfolio_market_stats(
    state: PortfolioRiskState,
    price_histories: dict[str, list[MarketPriceBar]],
) -> PortfolioMarketStats:
    notes: list[str] = []
    price_histories = {
        ticker: sorted([bar for bar in bars if state.as_of_date - timedelta(days=550) <= bar.bar_date < state.as_of_date], key=lambda bar: bar.bar_date)[-253:]
        for ticker, bars in price_histories.items()
    }
    required = (state.effective_policy or {}).get("min_history_returns", MIN_HISTORY_RETURNS)
    valid_histories = {}
    for ticker, bars in price_histories.items():
        bars = sorted(bars, key=lambda bar: bar.bar_date)
        if (len(bars) >= required + 1 and bars[-1].bar_date >= state.as_of_date - timedelta(days=5)
                and all(bar.adjusted_close_price is not None and _decimal(bar.adjusted_close_price).is_finite()
                        and bar.adjusted_close_price > 0 for bar in bars)):
            valid_histories[ticker] = bars
    missing = [p.ticker for p in state.positions if p.ticker not in valid_histories]
    if missing:
        notes.append("Insufficient current adjusted history: " + ", ".join(missing) + f". At least {required} completed daily returns are required.")
    returns_by_ticker = {
        ticker: _returns_by_date(bars)
        for ticker, bars in valid_histories.items()
        if len(bars) >= 3
    }
    weights = {
        position.ticker: float(position.market_value / state.nav)
        for position in state.positions
        if state.nav > 0 and position.market_value != 0
    }
    portfolio_returns = _portfolio_returns(weights, returns_by_ticker)
    if len(portfolio_returns) < required:
        portfolio_returns = {}
    if state.positions:
        covered = sum((p.market_value for p in state.positions if p.ticker in valid_histories), Decimal("0"))
        notes.append(f"History coverage: {covered} of {state.invested_value} invested; aligned returns: {len(portfolio_returns)}; target: 252.")
        notes.append("Historical drawdown models today's weights; actual account drawdown is tracked separately in Capital performance.")
    benchmark_returns = returns_by_ticker.get(BENCHMARK_TICKER, {})
    aligned_portfolio, aligned_benchmark = _align_series(
        portfolio_returns, benchmark_returns
    )

    if not portfolio_returns:
        notes.append("Portfolio volatility, VaR, and beta need market price history.")

    position_stats: dict[str, PositionMarketStats] = {}
    for position in state.positions:
        ticker_returns = list(returns_by_ticker.get(position.ticker, {}).values())
        ticker_benchmark, ticker_series = _align_series(
            benchmark_returns,
            returns_by_ticker.get(position.ticker, {}),
        )
        position_stats[position.ticker] = PositionMarketStats(
            volatility_pct=_volatility_pct(ticker_returns),
            beta_to_benchmark=_beta_pct(ticker_series, ticker_benchmark),
            liquidity_days=_liquidity_days(
                position, valid_histories.get(position.ticker, []),
                participation_pct=Decimal(str((state.effective_policy or {}).get("max_participation_pct", 10)))
            ),
        )

    liquidity_values = [
        stats.liquidity_days
        for stats in position_stats.values()
        if stats.liquidity_days is not None
    ]
    liquidity_days = max(liquidity_values) if liquidity_values and len(liquidity_values) == len(state.positions) else None
    if liquidity_days is None and state.positions:
        notes.append("Liquidity days need recent volume data.")

    return PortfolioMarketStats(
        portfolio_volatility_pct=_volatility_pct(list(portfolio_returns.values())),
        beta_to_benchmark=_beta_pct(aligned_portfolio, aligned_benchmark),
        max_drawdown_pct=_max_drawdown_from_fraction_returns(
            list(portfolio_returns.values())
        ),
        var_95_pct=_var_pct(list(portfolio_returns.values()), percentile=5),
        expected_shortfall_95_pct=_expected_shortfall_pct(
            list(portfolio_returns.values()), percentile=5
        ),
        liquidity_days=liquidity_days,
        position_stats=position_stats,
        correlation_pairs=_correlation_pairs(returns_by_ticker, state.positions),
        notes=notes,
    )


def evaluate_risk_policy(
    state: PortfolioRiskState,
    market_stats: PortfolioMarketStats,
    *,
    asset_class_exposure: list[RiskExposureBucketResponse],
    sector_exposure: list[RiskExposureBucketResponse],
) -> list[RiskMeasurementResponse]:
    metrics = _policy_metric_values(
        state, market_stats, asset_class_exposure, sector_exposure
    )
    checks = []
    if state.nav <= 0 or state.cash_balance < 0:
        checks.append(
            RiskMeasurementResponse(
                key="capital_solvency",
                name="Solvent, cash-funded portfolio",
                measurement_type="portfolio",
                value=state.nav,
                unit="currency",
                threshold_value=Decimal("0"),
                passed=False,
                severity="halt",
                message="NAV must be positive and cash cannot be negative.",
            )
        )
    for limit in policy_limits(state.effective_policy):
        value = metrics.get(limit["key"])
        threshold = Decimal(limit["threshold_value"])
        missing_required = (
            value is None
            and bool(state.positions)
            and str(limit["key"]) in REQUIRED_DATA_LIMIT_KEYS
        )
        passed = False if missing_required else _limit_passed(
            value, threshold, limit["direction"]
        )
        checks.append(
            RiskMeasurementResponse(
                key=limit["key"],
                name=limit["label"],
                measurement_type=limit["scope"],
                value=value,
                unit=limit["unit"],
                threshold_value=threshold,
                passed=passed,
                severity="warning"
                if missing_required
                else limit["severity"]
                if not passed
                else "info",
                message=_limit_message(limit, value, threshold, passed),
            )
        )
    return checks


def risk_level_from_measurements(measurements: list[RiskMeasurementResponse]) -> str:
    failed = [measurement for measurement in measurements if not measurement.passed]
    if not failed:
        return "normal"

    severities = {measurement.severity for measurement in failed}
    if "halt" in severities:
        return "halt"
    if "suspend" in severities:
        return "suspend"
    if "reduce" in severities or len(failed) >= 3:
        return "reduce"
    return "warning"


def standard_stress_scenarios(state: PortfolioRiskState) -> list[dict]:
    largest_position = max(
        (item for item in state.positions if item.ticker not in CASH_LIKE_TICKERS),
        key=lambda item: item.exposure_value, default=None,
    )
    largest_sector = _largest_sector(state)
    scenarios = [
        {
            "name": "Market -5%",
            "scenario_type": "market",
            "market_shock_pct": Decimal("-5"),
            "sector_shocks_pct": {},
            "ticker_shocks_pct": {},
            "cash_shock_pct": Decimal("0"),
            "notes": ["Broad risk-off move across all open positions."],
        },
        {
            "name": "Market -10%",
            "scenario_type": "market",
            "market_shock_pct": Decimal("-10"),
            "sector_shocks_pct": {},
            "ticker_shocks_pct": {},
            "cash_shock_pct": Decimal("0"),
            "notes": ["Severe market drawdown across all open positions."],
        },
        {
            "name": "Market -20%",
            "scenario_type": "market",
            "market_shock_pct": Decimal("-20"),
            "sector_shocks_pct": {},
            "ticker_shocks_pct": {},
            "cash_shock_pct": Decimal("0"),
            "notes": ["Crash scenario for portfolio survival review."],
        },
        {
            "name": "Cash withdrawal -10%",
            "scenario_type": "cash",
            "market_shock_pct": Decimal("0"),
            "sector_shocks_pct": {},
            "ticker_shocks_pct": {},
            "cash_shock_pct": Decimal("-10"),
            "notes": [
                "Liquidity pressure from capital withdrawal or operational need."
            ],
        },
    ]
    if any(position.market_value < 0 for position in state.positions):
        for rally in (10, 20):
            scenarios.append({
                "name": f"Market +{rally}%", "scenario_type": "market",
                "market_shock_pct": Decimal(rally), "sector_shocks_pct": {},
                "ticker_shocks_pct": {}, "cash_shock_pct": Decimal("0"),
                "notes": ["Rising prices increase short-cover liabilities."],
            })
    if largest_position is not None:
        single_shock = Decimal("25") if largest_position.market_value < 0 else Decimal("-25")
        scenarios.append(
            {
                "name": f"{largest_position.ticker} {single_shock:+}%",
                "scenario_type": "single_name",
                "market_shock_pct": Decimal("0"),
                "sector_shocks_pct": {},
                "ticker_shocks_pct": {largest_position.ticker: single_shock},
                "cash_shock_pct": Decimal("0"),
                "notes": ["Largest position idiosyncratic shock."],
            }
        )
    if largest_sector is not None:
        sector_net = sum((position.market_value for position in state.positions
                          if (position.sector or "Unclassified") == largest_sector), Decimal("0"))
        sector_shock = Decimal("15") if sector_net < 0 else Decimal("-15")
        scenarios.append(
            {
                "name": f"{largest_sector} {sector_shock:+}%",
                "scenario_type": "sector",
                "market_shock_pct": Decimal("0"),
                "sector_shocks_pct": {largest_sector: sector_shock},
                "ticker_shocks_pct": {},
                "cash_shock_pct": Decimal("0"),
                "notes": ["Largest sector shock."],
            }
        )
    return scenarios


def run_stress_scenario(
    state: PortfolioRiskState,
    scenario: dict,
) -> StressTestResultResponse:
    nav_before = state.nav
    stressed_cash = state.cash_balance + (
        state.nav * (_decimal(scenario.get("cash_shock_pct")) / Decimal("100"))
    )
    stressed_positions = []
    for position in state.positions:
        shock = _position_shock(position, scenario)
        stressed_value = money(
            position.market_value * (Decimal("1") + shock / Decimal("100"))
        )
        stressed_positions.append((position, stressed_value, shock))

    nav_after = money(
        stressed_cash + sum((value for _, value, _ in stressed_positions), Decimal("0"))
    )
    nav_impact = money(nav_after - nav_before)
    nav_impact_pct = percent(nav_impact, nav_before)
    worst_positions = sorted(
        [
            {
                "ticker": position.ticker,
                "shock_pct": str(shock),
                "impact": str(money(value - position.market_value)),
                "impact_pct_nav": str(
                    percent(value - position.market_value, nav_before)
                ),
            }
            for position, value, shock in stressed_positions
            if shock != 0
        ],
        key=lambda item: Decimal(item["impact"]),
    )[:5]

    return StressTestResultResponse(
        scenario_name=str(scenario["name"]),
        scenario_type=str(scenario["scenario_type"]),
        nav_before=nav_before,
        nav_after=nav_after,
        nav_impact=nav_impact,
        nav_impact_pct=nav_impact_pct,
        severity=("reduce" if stressed_cash < 0 else "info") if scenario.get("scenario_type") == "cash" else _stress_severity(nav_impact_pct),
        worst_positions=worst_positions,
        notes=[str(note) for note in scenario.get("notes", [])],
    )


async def _load_current_state(
    session: AsyncSession,
    user: AuthenticatedUser,
) -> tuple[PortfolioRiskState, dict[str, list[MarketPriceBar]]]:
    portfolio = await get_or_create_default_portfolio(session, user)
    cash_balance = await _cash_balance(session, portfolio)
    positions = list(
        await session.scalars(
            select(Position)
            .options(selectinload(Position.instrument))
            .where(Position.portfolio_id == portfolio.id)
            .where(Position.quantity > 0)
            .order_by(Position.market_value.desc())
        )
    )
    risk_positions = [
        RiskPosition(
            instrument_id=position.instrument_id,
            ticker=position.instrument.ticker,
            name=position.instrument.name,
            asset_class=position.instrument.asset_class,
            sector=position.instrument.sector,
            quantity=position.quantity,
            average_cost=position.average_cost,
            market_value=(-position.market_value if getattr(position, "exposure_side", None) == "short" else position.market_value),
            unrealized_pnl=position.unrealized_pnl,
        )
        for position in positions
    ]
    invested_value = money(
        sum((position.market_value for position in risk_positions), Decimal("0"))
    )
    nav = money(cash_balance + invested_value)
    state = PortfolioRiskState(
        portfolio_id=portfolio.id,
        portfolio_name=portfolio.name,
        calculated_at=datetime.now(timezone.utc),
        as_of_date=date.today(),
        nav=nav,
        cash_balance=cash_balance,
        invested_value=invested_value,
        positions=risk_positions,
        base_currency=portfolio.base_currency,
    )
    from dataclasses import replace
    from app.services.paper_fund.capital import capital_policy
    state = replace(state, effective_policy=await capital_policy(session, portfolio.id, profile=portfolio.risk_profile))
    histories = await _load_price_histories(session, risk_positions, as_of=state.as_of_date)
    return state, histories


async def _cash_balance(session: AsyncSession, portfolio: Portfolio) -> Decimal:
    return await cash_balance_in_base(session, portfolio)


async def _load_price_histories(
    session: AsyncSession,
    positions: list[RiskPosition],
    *, as_of: date | None = None,
) -> dict[str, list[MarketPriceBar]]:
    as_of = as_of or date.today()
    tickers = {position.ticker for position in positions}
    tickers.add(BENCHMARK_TICKER)
    instruments = list(
        await session.scalars(select(Instrument).where(Instrument.ticker.in_(tickers)))
    )
    instrument_by_id = {instrument.id: instrument for instrument in instruments}
    if not instrument_by_id:
        return {}
    # Risk calculations need prices and volume, not full vendor payloads or
    # OHLC metadata. Large batches otherwise hold execution's account lock
    # while unnecessary JSON travels through the remote database pooler.
    rows = await session.execute(
            select(MarketPriceBar.instrument_id, MarketPriceBar.bar_date,
                   MarketPriceBar.source, MarketPriceBar.close_price,
                   MarketPriceBar.adjusted_close_price, MarketPriceBar.volume,
                   MarketPriceBar.raw_payload["close"].label("raw_close"))
            .where(MarketPriceBar.instrument_id.in_(instrument_by_id))
            .where(MarketPriceBar.source.in_(("yahoo", "tiingo")))
            .where(MarketPriceBar.bar_date < as_of, MarketPriceBar.bar_date >= as_of - timedelta(days=550))
            .order_by(MarketPriceBar.instrument_id, MarketPriceBar.bar_date)
    )
    bars = [MarketPriceBar(instrument_id=row.instrument_id, bar_date=row.bar_date,
                          source=row.source, close_price=row.close_price,
                          adjusted_close_price=row.adjusted_close_price, volume=row.volume,
                          raw_payload={"close": row.raw_close}) for row in rows]
    # One completed bar per instrument/date. Tiingo wins over Yahoo; intraday
    # live bars are intentionally excluded from adjusted daily risk history.
    deduped: dict[tuple, MarketPriceBar] = {}
    for bar in bars:
        key = (bar.instrument_id, bar.bar_date)
        existing = deduped.get(key)
        if existing is None or (existing.source != "tiingo" and bar.source == "tiingo"):
            deduped[key] = bar

    histories: dict[str, list[MarketPriceBar]] = {}
    for bar in sorted(deduped.values(), key=lambda item: item.bar_date):
        instrument = instrument_by_id[bar.instrument_id]
        histories.setdefault(instrument.ticker, []).append(bar)
    return histories


def _policy_version(effective=None):
    if effective is None:
        return RISK_POLICY_VERSION
    import hashlib
    import json
    digest = hashlib.sha256(json.dumps(effective, sort_keys=True).encode()).hexdigest()[:12]
    return f"{RISK_POLICY_VERSION}:{effective.get('profile', 'custom')}:{digest}"


async def _get_or_create_policy_version(session: AsyncSession, effective=None) -> RiskPolicyVersion:
    policy = await session.scalar(
        select(RiskPolicyVersion).where(
            RiskPolicyVersion.name == RISK_POLICY_NAME,
            RiskPolicyVersion.version == _policy_version(effective),
        )
    )
    if policy is not None:
        return policy
    statement = pg_insert(RiskPolicyVersion).values(
        name=RISK_POLICY_NAME,
        version=_policy_version(effective),
        status="active",
        effective_at=datetime.now(timezone.utc),
        limits={"limits": policy_limits(effective), "execution_policy": effective},
        hierarchy={"levels": RISK_HIERARCHY},
        notes="Phase-one policy seeded from the fund scope.",
    ).on_conflict_do_nothing(index_elements=["name", "version"])
    await session.execute(statement)
    return await session.scalar(select(RiskPolicyVersion).where(
        RiskPolicyVersion.name == RISK_POLICY_NAME,
        RiskPolicyVersion.version == _policy_version(effective)))


def policy_limits(effective=None):
    mapping = {"max_single_equity_position_pct": "max_position_pct", "max_sector_exposure_pct": "max_sector_pct",
               "min_cash_allocation_pct": "cash_reserve_pct"}
    return [{**limit, "threshold_value": str((effective or {}).get(mapping.get(limit["key"], limit["key"]), limit["threshold_value"])),
             "description": f"Enforced Capital {effective['profile']} profile limit." if effective and 'profile' in effective else limit['description']}
            for limit in DEFAULT_POLICY_LIMITS]


def default_policy_response(effective=None) -> RiskPolicyResponse:
    return RiskPolicyResponse(
        name=RISK_POLICY_NAME,
        version=_policy_version(effective),
        status="active",
        hierarchy=RISK_HIERARCHY,
        limits=[
            RiskPolicyLimitResponse(
                key=str(limit["key"]),
                label=str(limit["label"]),
                threshold_value=Decimal(str(limit["threshold_value"])),
                unit=str(limit["unit"]),
                scope=str(limit["scope"]),
                severity=str(limit["severity"]),
                direction=str(limit["direction"]),
                description=str(limit["description"]),
            )
            for limit in policy_limits(effective)
        ],
    )


def _snapshot_response(
    state: PortfolioRiskState,
    market_stats: PortfolioMarketStats,
    *,
    risk_level: str,
) -> RiskSnapshotResponse:
    top_weights = sorted(
        [_weight_pct(position.exposure_value, state.nav) for position in state.positions
         if position.ticker not in CASH_LIKE_TICKERS],
        reverse=True,
    )
    return RiskSnapshotResponse(
        portfolio_id=state.portfolio_id,
        portfolio_name=state.portfolio_name,
        calculated_at=state.calculated_at,
        as_of_date=state.as_of_date,
        nav=state.nav,
        cash_balance=state.cash_balance,
        invested_value=state.invested_value,
        cash_pct=_weight_pct(state.cash_balance, state.nav),
        gross_exposure_pct=_weight_pct(
            sum(
                (position.exposure_value for position in state.positions), Decimal("0")
            ),
            state.nav,
        ),
        net_exposure_pct=_weight_pct(
            sum((position.market_value for position in state.positions), Decimal("0")),
            state.nav,
        ),
        top_position_pct=top_weights[0] if top_weights else Decimal("0.0000"),
        top5_concentration_pct=sum(top_weights[:5], Decimal("0")).quantize(
            Decimal("0.0001")
        ),
        portfolio_volatility_pct=market_stats.portfolio_volatility_pct,
        beta_to_benchmark=market_stats.beta_to_benchmark,
        max_drawdown_pct=market_stats.max_drawdown_pct,
        var_95_pct=market_stats.var_95_pct,
        expected_shortfall_95_pct=market_stats.expected_shortfall_95_pct,
        liquidity_days=market_stats.liquidity_days,
        risk_level=risk_level,
        risk_level_label=_risk_level_label(risk_level),
    )


def _position_responses(
    state: PortfolioRiskState,
    market_stats: PortfolioMarketStats,
) -> list[RiskPositionResponse]:
    stats_by_ticker = market_stats.position_stats or {}
    return [
        RiskPositionResponse(
            instrument_id=position.instrument_id,
            ticker=position.ticker,
            name=position.name,
            asset_class=position.asset_class,
            sector=position.sector,
            quantity=position.quantity,
            average_cost=position.average_cost,
            market_value=position.market_value,
            unrealized_pnl=position.unrealized_pnl,
            weight_pct=_weight_pct(position.market_value, state.nav),
            volatility_pct=stats_by_ticker.get(
                position.ticker, PositionMarketStats()
            ).volatility_pct,
            beta_to_benchmark=stats_by_ticker.get(
                position.ticker, PositionMarketStats()
            ).beta_to_benchmark,
            liquidity_days=stats_by_ticker.get(
                position.ticker, PositionMarketStats()
            ).liquidity_days,
        )
        for position in state.positions
    ]


def _exposure_buckets(
    positions: list[RiskPosition],
    nav: Decimal,
    *,
    key_fn,
) -> list[RiskExposureBucketResponse]:
    values: dict[str, Decimal] = {}
    for position in positions:
        key = str(key_fn(position))
        values[key] = values.get(key, Decimal("0")) + position.exposure_value
    return [
        RiskExposureBucketResponse(
            name=name,
            market_value=money(value),
            exposure_pct=_weight_pct(value, nav),
        )
        for name, value in sorted(
            values.items(), key=lambda item: item[1], reverse=True
        )
    ]


def _policy_metric_values(
    state: PortfolioRiskState,
    market_stats: PortfolioMarketStats,
    asset_class_exposure: list[RiskExposureBucketResponse],
    sector_exposure: list[RiskExposureBucketResponse],
) -> dict[str, Decimal | None]:
    top_weights = sorted(
        [_weight_pct(position.exposure_value, state.nav) for position in state.positions
         if position.ticker not in CASH_LIKE_TICKERS],
        reverse=True,
    )
    largest_equity = max(
        [
            _weight_pct(position.exposure_value, state.nav)
            for position in state.positions
            if position.asset_class == "equity"
        ],
        default=Decimal("0.0000"),
    )
    largest_etf = max(
        [
            _weight_pct(position.exposure_value, state.nav)
            for position in state.positions
            if position.asset_class == "etf" and position.ticker not in CASH_LIKE_TICKERS
        ],
        default=Decimal("0.0000"),
    )
    largest_sector = max(
        [bucket.exposure_pct for bucket in sector_exposure if bucket.name != "Treasury Bills"],
        default=Decimal("0.0000"),
    )
    gross_exposure = _weight_pct(
        sum((position.exposure_value for position in state.positions), Decimal("0")),
        state.nav,
    )
    return {
        "max_single_equity_position_pct": largest_equity,
        "max_etf_position_pct": largest_etf,
        "max_sector_exposure_pct": largest_sector,
        "min_cash_allocation_pct": _weight_pct(state.cash_balance, state.nav),
        "max_gross_exposure_pct": gross_exposure,
        "max_top5_concentration_pct": sum(top_weights[:5], Decimal("0")).quantize(
            Decimal("0.0001")
        ),
        "max_portfolio_volatility_pct": market_stats.portfolio_volatility_pct,
        "max_var_95_pct": market_stats.var_95_pct,
        "max_expected_shortfall_95_pct": market_stats.expected_shortfall_95_pct,
        "max_liquidity_days": market_stats.liquidity_days,
    }


def _limit_passed(
    value: Decimal | None,
    threshold: Decimal,
    direction: str,
) -> bool:
    if value is None:
        return True
    if direction == "gte":
        return value >= threshold
    if direction == "lte_abs":
        return abs(value) <= threshold
    return value <= threshold


def _limit_message(
    limit: dict,
    value: Decimal | None,
    threshold: Decimal,
    passed: bool,
) -> str:
    if value is None:
        return f"{limit['label']} cannot be measured yet."
    comparator = "above" if str(limit["direction"]).startswith("lte") else "below"
    if passed:
        return f"{limit['label']} is within policy at {value} {limit['unit']}."
    return f"{limit['label']} is {comparator} policy: {value} vs {threshold} {limit['unit']}."


def _returns_by_date(bars: list[MarketPriceBar]) -> dict[ReturnPeriod, float]:
    sorted_bars = sorted(bars, key=lambda bar: bar.bar_date)
    returns = {}
    for previous, current in zip(sorted_bars, sorted_bars[1:]):
        start = previous.adjusted_close_price or previous.close_price
        end = current.adjusted_close_price or current.close_price
        if start == 0:
            continue
        # A two-session return must not align with another holding's one-session
        # return merely because both end on the same day.
        returns[(previous.bar_date, current.bar_date)] = float((end - start) / start)
    return returns


def _portfolio_returns(
    weights: dict[str, float],
    returns_by_ticker: dict[str, dict[ReturnPeriod, float]],
) -> dict[ReturnPeriod, float]:
    if not weights:
        return {}
    common_dates = None
    for ticker in weights:
        ticker_dates = set(returns_by_ticker.get(ticker, {}))
        if not ticker_dates:
            return {}
        common_dates = (
            ticker_dates if common_dates is None else common_dates & ticker_dates
        )
    if not common_dates:
        return {}
    return {
        item_date: sum(
            weights[ticker] * returns_by_ticker.get(ticker, {}).get(item_date, 0.0)
            for ticker in weights
        )
        for item_date in sorted(common_dates)
    }


def _align_series(
    first: dict[ReturnPeriod, float],
    second: dict[ReturnPeriod, float],
) -> tuple[list[float], list[float]]:
    common_dates = sorted(set(first) & set(second))
    return [first[item] for item in common_dates], [
        second[item] for item in common_dates
    ]


def _volatility_pct(returns: list[float]) -> Decimal | None:
    if len(returns) < MIN_HISTORY_RETURNS:
        return None
    mean = sum(returns) / len(returns)
    variance = sum((item - mean) ** 2 for item in returns) / (len(returns) - 1)
    return _decimal4(sqrt(variance) * sqrt(252) * 100)


def _beta_pct(series: list[float], benchmark: list[float]) -> Decimal | None:
    if len(series) < MIN_HISTORY_RETURNS or len(series) != len(benchmark):
        return None
    benchmark_mean = sum(benchmark) / len(benchmark)
    series_mean = sum(series) / len(series)
    variance = sum((item - benchmark_mean) ** 2 for item in benchmark)
    if variance == 0:
        return None
    covariance = sum(
        (series_item - series_mean) * (benchmark_item - benchmark_mean)
        for series_item, benchmark_item in zip(series, benchmark)
    )
    return _decimal4(covariance / variance)


def _max_drawdown_from_fraction_returns(returns: list[float]) -> Decimal | None:
    if not returns:
        return None
    equity = 1.0
    peak = 1.0
    worst = 0.0
    for value in returns:
        equity *= 1 + value
        peak = max(peak, equity)
        if peak != 0:
            worst = min(worst, (equity - peak) / peak)
    return _decimal4(worst * 100)


def _var_pct(returns: list[float], percentile: int) -> Decimal | None:
    if len(returns) < MIN_HISTORY_RETURNS:
        return None
    sorted_returns = sorted(returns)
    index = max(int(len(sorted_returns) * percentile / 100) - 1, 0)
    return _decimal4(max(0, -sorted_returns[index] * 100))


def _expected_shortfall_pct(returns: list[float], percentile: int) -> Decimal | None:
    value_at_risk = _var_pct(returns, percentile)
    if value_at_risk is None:
        return None
    sorted_returns = sorted(returns)
    threshold = sorted_returns[max(int(len(returns) * percentile / 100) - 1, 0)]
    tail = [item for item in returns if item <= threshold]
    if not tail:
        return value_at_risk
    return _decimal4(max(0, -(sum(tail) / len(tail)) * 100))


def _liquidity_days(
    position: RiskPosition,
    bars: list[MarketPriceBar],
    *, participation_pct: Decimal = Decimal("10"),
) -> Decimal | None:
    recent = [
        bar for bar in sorted(bars, key=lambda item: item.bar_date)[-20:] if bar.volume is not None and bar.volume >= 0
    ]
    if len(recent) < 15 or participation_pct <= 0:
        return None
    dollar_volumes = []
    for bar in recent:
        price = _decimal((getattr(bar, "raw_payload", None) or {}).get("close") or bar.close_price)
        if not price.is_finite() or price <= 0:
            return None
        dollar_volumes.append(price * Decimal(bar.volume or 0))
    average_dollar_volume = sum(dollar_volumes, Decimal("0")) / Decimal(
        len(dollar_volumes)
    )
    if average_dollar_volume <= 0:
        return None
    daily_capacity = average_dollar_volume * participation_pct / 100
    return _decimal4(float(abs(position.market_value) / daily_capacity))


def _correlation_pairs(
    returns_by_ticker: dict[str, dict[ReturnPeriod, float]],
    positions: list[RiskPosition],
) -> list[CorrelationPairResponse]:
    tickers = [position.ticker for position in positions]
    pairs: list[CorrelationPairResponse] = []
    for index, ticker_a in enumerate(tickers):
        for ticker_b in tickers[index + 1 :]:
            series_a, series_b = _align_series(
                returns_by_ticker.get(ticker_a, {}),
                returns_by_ticker.get(ticker_b, {}),
            )
            correlation = _correlation(series_a, series_b)
            if correlation is None:
                continue
            pairs.append(
                CorrelationPairResponse(
                    ticker_a=ticker_a,
                    ticker_b=ticker_b,
                    correlation=correlation,
                )
            )
    return sorted(pairs, key=lambda item: abs(item.correlation), reverse=True)


def _correlation(first: list[float], second: list[float]) -> Decimal | None:
    if len(first) < MIN_HISTORY_RETURNS or len(first) != len(second):
        return None
    first_mean = sum(first) / len(first)
    second_mean = sum(second) / len(second)
    first_var = sum((item - first_mean) ** 2 for item in first)
    second_var = sum((item - second_mean) ** 2 for item in second)
    if first_var == 0 or second_var == 0:
        return None
    covariance = sum(
        (first_item - first_mean) * (second_item - second_mean)
        for first_item, second_item in zip(first, second)
    )
    return _decimal4(covariance / sqrt(first_var * second_var))


async def _load_fx_rates_for_pre_trade(
    session: AsyncSession,
    state: PortfolioRiskState,
    payload: PreTradeRiskCheckCreate,
) -> dict:
    base = state.base_currency.strip().upper()
    currency = payload.instrument.currency.strip().upper()
    if currency == base:
        return {}

    fx_rates = await load_fx_rates(session)
    if currency == "NGN" and base == "USD" and fx_rates.get(("USD", "NGN")) is None:
        await refresh_fx_rates(session)
        fx_rates = await load_fx_rates(session)
    return fx_rates


def _pre_trade_price_in_base(
    state: PortfolioRiskState,
    payload: PreTradeRiskCheckCreate,
    fx_rates: dict,
    messages: list[str],
) -> Decimal:
    base = state.base_currency.strip().upper()
    currency = payload.instrument.currency.strip().upper()
    if currency == base:
        return payload.price

    if currency == "NGN" and base == "USD":
        converted = convert_to_usd(payload.price, "NGN", fx_rates)
        if converted is not None:
            return converted

    messages.append(
        f"{payload.instrument.ticker} price could not be converted from "
        f"{currency} to {base} for pre-trade risk."
    )
    return payload.price


def pre_trade_request_fingerprint(payload: PreTradeRiskCheckCreate) -> dict:
    instrument = payload.instrument
    return {
        "ticker": instrument.ticker.strip().upper(),
        "name": instrument.name.strip(),
        "asset_class": instrument.asset_class.strip().lower(),
        "exchange": _optional_fingerprint_value(instrument.exchange),
        "currency": instrument.currency.strip().upper(),
        "sector": _optional_fingerprint_value(instrument.sector),
        "industry": _optional_fingerprint_value(instrument.industry),
        "side": payload.side.strip().lower(),
        "quantity": _decimal_fingerprint(payload.quantity),
        "price": _decimal_fingerprint(payload.price),
        "fees": _decimal_fingerprint(payload.fees),
    }


def _optional_fingerprint_value(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _decimal_fingerprint(value: Decimal) -> str:
    normalized = value.normalize()
    text = format(normalized, "f")
    if "." not in text:
        return text
    return text.rstrip("0").rstrip(".") or "0"


def _apply_trade_to_state(
    state: PortfolioRiskState,
    payload: PreTradeRiskCheckCreate,
    *,
    fx_rates: dict,
) -> tuple[PortfolioRiskState, Decimal, list[str]]:
    ticker = payload.instrument.ticker.upper()
    messages: list[str] = []
    trade_price = _pre_trade_price_in_base(state, payload, fx_rates, messages)
    trade_value = money(payload.quantity * trade_price)
    converted_fees = amount_in_base(
        payload.fees, payload.instrument.currency, state.base_currency, fx_rates
    )
    if converted_fees is None:
        messages.append("Trade fees could not be converted to the portfolio base currency.")
        converted_fees = Decimal("0")
    fees = money(converted_fees)
    cash_impact = -(trade_value + fees)
    if payload.side == "sell":
        cash_impact = trade_value - fees

    positions = list(state.positions)
    existing_index = next(
        (
            index
            for index, position in enumerate(positions)
            if position.ticker == ticker
        ),
        None,
    )
    if existing_index is None:
        if payload.side == "sell":
            messages.append("Sell order has no existing long position.")
        positions.append(
            RiskPosition(
                instrument_id=None,
                ticker=ticker,
                name=payload.instrument.name,
                asset_class=payload.instrument.asset_class,
                sector=payload.instrument.sector,
                quantity=payload.quantity if payload.side == "buy" else Decimal("0"),
                average_cost=trade_price,
                market_value=(
                    money(payload.quantity * trade_price)
                    if payload.side == "buy"
                    else Decimal("0")
                ),
                unrealized_pnl=Decimal("0"),
            )
        )
    else:
        existing = positions[existing_index]
        if existing.market_value < 0:
            return state, Decimal("0"), ["Trade has no existing long position; close the short hedge through its managed exit."]
        quantity = (
            existing.quantity + payload.quantity
            if payload.side == "buy"
            else existing.quantity - payload.quantity
        )
        if quantity < 0:
            messages.append("Sell quantity exceeds the current position.")
            quantity = Decimal("0")
        mark_price = (
            existing.market_value / existing.quantity
            if existing.quantity > 0 else trade_price
        )
        average_cost = existing.average_cost
        if payload.side == "buy" and quantity > 0:
            average_cost = (
                existing.quantity * existing.average_cost + payload.quantity * trade_price
            ) / quantity
        market_value = money(quantity * mark_price)
        positions[existing_index] = RiskPosition(
            instrument_id=existing.instrument_id,
            ticker=existing.ticker,
            name=existing.name,
            asset_class=existing.asset_class,
            sector=existing.sector,
            quantity=quantity,
            average_cost=average_cost,
            market_value=market_value,
            unrealized_pnl=money((mark_price - average_cost) * quantity),
        )

    positions = [position for position in positions if position.quantity > 0]
    cash_balance = money(state.cash_balance + cash_impact)
    if cash_balance < 0:
        messages.append("Trade exceeds available cash including fees.")
    invested_value = money(
        sum((position.market_value for position in positions), Decimal("0"))
    )
    nav = money(cash_balance + invested_value)
    if nav <= 0:
        messages.append("Portfolio has non-positive NAV after this trade.")
    return (
        PortfolioRiskState(
            portfolio_id=state.portfolio_id,
            portfolio_name=state.portfolio_name,
            calculated_at=datetime.now(timezone.utc),
            as_of_date=payload.trade_date.date(),
            nav=nav,
            cash_balance=cash_balance,
            invested_value=invested_value,
            positions=positions,
            base_currency=state.base_currency,
            effective_policy=state.effective_policy,
        ),
        cash_impact,
        messages,
    )


def _pre_trade_decision(
    risk_level: str,
    failed_checks: list[RiskMeasurementResponse],
    messages: list[str],
    stress_tests: list[StressTestResultResponse],
) -> str:
    if any(
        "exceeds the current position" in message
        or "no existing long position" in message
        or "could not be converted" in message
        or "exceeds available cash" in message
        or "non-positive NAV" in message
        for message in messages
    ):
        return "reject"
    stress_severities = {stress.severity for stress in stress_tests}
    if risk_level == "halt":
        return "reject"
    if risk_level in {"reduce", "suspend", "defensive"} or stress_severities & {
        "halt",
        "reduce",
    }:
        return "reduce_or_review"
    if failed_checks or "warning" in stress_severities:
        return "review"
    return "approve"


def _custom_scenario_from_payload(payload: StressScenarioCreate) -> dict:
    return {
        "name": payload.name,
        "scenario_type": "custom",
        "market_shock_pct": payload.market_shock_pct,
        "sector_shocks_pct": {
            key: value for key, value in payload.sector_shocks_pct.items()
        },
        "ticker_shocks_pct": {
            key.upper(): value for key, value in payload.ticker_shocks_pct.items()
        },
        "cash_shock_pct": payload.cash_shock_pct,
        "notes": [payload.notes] if payload.notes else [],
    }


def _position_shock(position: RiskPosition, scenario: dict) -> Decimal:
    if position.ticker in CASH_LIKE_TICKERS:
        return Decimal("0")
    shock = _decimal(scenario.get("market_shock_pct"))
    sector_shocks = scenario.get("sector_shocks_pct") or {}
    ticker_shocks = scenario.get("ticker_shocks_pct") or {}
    if position.sector and position.sector in sector_shocks:
        shock += _decimal(sector_shocks[position.sector])
    if position.ticker in ticker_shocks:
        shock += _decimal(ticker_shocks[position.ticker])
    return shock


def _largest_sector(state: PortfolioRiskState) -> str | None:
    values: dict[str, Decimal] = {}
    for position in state.positions:
        if position.ticker in CASH_LIKE_TICKERS:
            continue
        sector = position.sector or "Unclassified"
        values[sector] = values.get(sector, Decimal("0")) + position.exposure_value
    if not values:
        return None
    return max(values.items(), key=lambda item: item[1])[0]


def _stress_severity(nav_impact_pct: Decimal) -> str:
    loss = abs(nav_impact_pct) if nav_impact_pct < 0 else Decimal("0")
    if loss >= Decimal("20"):
        return "halt"
    if loss >= Decimal("10"):
        return "reduce"
    if loss >= Decimal("5"):
        return "warning"
    return "info"


def _risk_level_label(risk_level: str) -> str:
    labels = {
        "normal": "Normal",
        "warning": "Warning",
        "reduce": "Reduce risk",
        "suspend": "Suspend strategy",
        "defensive": "Defensive mode",
        "halt": "Trading halt",
    }
    return labels.get(risk_level, risk_level.title())


def _weight_pct(value: Decimal, nav: Decimal) -> Decimal:
    if nav == 0:
        return Decimal("0.0000")
    return ((value / nav) * Decimal("100")).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP
    )


def _decimal(value: object) -> Decimal:
    if value is None:
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return Decimal("0")


def _decimal4(value: float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _json_payload(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): _json_payload(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_payload(item) for item in value]
    return value
