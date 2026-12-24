import enum
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class AssetClass(str, enum.Enum):
    EQUITY = "equity"
    ETF = "etf"
    BOND = "bond"
    COMMODITY = "commodity"
    CASH_EQUIVALENT = "cash_equivalent"
    OTHER = "other"


class TradeSide(str, enum.Enum):
    BUY = "buy"
    SELL = "sell"


class TradeStatus(str, enum.Enum):
    PLANNED = "planned"
    SUBMITTED = "submitted"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class RecommendationAction(str, enum.Enum):
    BUY = "buy"
    HOLD = "hold"
    SELL = "sell"
    WATCH = "watch"
    AVOID = "avoid"


class DecisionOutcome(str, enum.Enum):
    ACCEPTED = "accepted"
    OVERRIDDEN = "overridden"
    DEFERRED = "deferred"
    REJECTED = "rejected"


class EvidenceSourceType(str, enum.Enum):
    MARKET_DATA = "market_data"
    FUNDAMENTAL_DATA = "fundamental_data"
    FILING = "filing"
    NEWS = "news"
    MODEL_OUTPUT = "model_output"
    MANUAL_RESEARCH = "manual_research"
    OTHER = "other"


class RiskSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    REDUCE = "reduce"
    SUSPEND = "suspend"
    HALT = "halt"


class Instrument(Base, TimestampMixin):
    __tablename__ = "instruments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ticker: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_class: Mapped[str] = mapped_column(String(32), nullable=False)
    exchange: Mapped[str | None] = mapped_column(String(64))
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    sector: Mapped[str | None] = mapped_column(String(128))
    industry: Mapped[str | None] = mapped_column(String(128))
    execution_metadata: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")
    metadata_next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    positions: Mapped[list["Position"]] = relationship(back_populates="instrument")
    trades: Mapped[list["Trade"]] = relationship(back_populates="instrument")
    recommendations: Mapped[list["ModelRecommendation"]] = relationship(
        back_populates="instrument"
    )
    ticker_memos: Mapped[list["TickerMemo"]] = relationship(back_populates="instrument")
    market_price_bars: Mapped[list["MarketPriceBar"]] = relationship(
        back_populates="instrument"
    )
    feature_snapshots: Mapped[list["TickerFeatureSnapshot"]] = relationship(
        back_populates="instrument"
    )
    training_labels: Mapped[list["TickerTrainingLabel"]] = relationship(
        back_populates="instrument",
        foreign_keys="TickerTrainingLabel.instrument_id",
    )
    quote: Mapped["InstrumentQuote | None"] = relationship(
        back_populates="instrument", uselist=False
    )
    triage_runs: Mapped[list["TickerTriageRun"]] = relationship(
        back_populates="instrument"
    )


class Portfolio(Base, TimestampMixin):
    __tablename__ = "portfolios"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    base_currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    mandate: Mapped[str | None] = mapped_column(Text)
    initial_capital: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    trading_mode: Mapped[str] = mapped_column(String(16), nullable=False, default="manual", server_default="manual")
    risk_profile: Mapped[str] = mapped_column(String(16), nullable=False, default="medium", server_default="medium")

    cash_entries: Mapped[list["CashLedgerEntry"]] = relationship(
        back_populates="portfolio"
    )
    positions: Mapped[list["Position"]] = relationship(back_populates="portfolio")
    trades: Mapped[list["Trade"]] = relationship(back_populates="portfolio")
    risk_limits: Mapped[list["RiskLimit"]] = relationship(back_populates="portfolio")
    risk_snapshots: Mapped[list["PortfolioRiskSnapshot"]] = relationship(
        back_populates="portfolio"
    )
    report_snapshots: Mapped[list["ReportSnapshot"]] = relationship(
        back_populates="portfolio"
    )

    __table_args__ = (
        CheckConstraint("trading_mode IN ('manual','automatic')", name="ck_portfolio_trading_mode"),
        CheckConstraint("risk_profile IN ('low','medium','high')", name="ck_portfolio_risk_profile"),
        Index("ix_portfolios_owner_user_id_unique", "owner_user_id", unique=True),
        Index("ix_portfolios_owner_name", "owner_user_id", "name", unique=True),
    )


class ReportSnapshot(Base, TimestampMixin):
    __tablename__ = "report_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("portfolios.id"), nullable=False, index=True
    )
    report_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    period_label: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    nav: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    return_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    portfolio: Mapped["Portfolio"] = relationship(back_populates="report_snapshots")

    __table_args__ = (
        Index(
            "ix_report_snapshots_owner_kind_period",
            "owner_user_id",
            "report_kind",
            "period_start",
        ),
        Index(
            "ix_report_snapshots_owner_created",
            "owner_user_id",
            "created_at",
        ),
    )


class CashLedgerEntry(Base, TimestampMixin):
    __tablename__ = "cash_ledger_entries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("portfolios.id"), nullable=False, index=True
    )
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    entry_type: Mapped[str] = mapped_column(String(64), nullable=False)
    platform: Mapped[str] = mapped_column(String(64), nullable=False, default="manual")
    description: Mapped[str | None] = mapped_column(Text)
    source_reference: Mapped[str | None] = mapped_column(String(255))
    idempotency_key: Mapped[str | None] = mapped_column(String(128))

    portfolio: Mapped["Portfolio"] = relationship(back_populates="cash_entries")

    __table_args__ = (
        Index(
            "uq_cash_ledger_entries_portfolio_idempotency_key",
            "portfolio_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )


class Position(Base, TimestampMixin):
    __tablename__ = "positions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("portfolios.id"), nullable=False, index=True
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(24, 8), nullable=False)
    exposure_side: Mapped[str] = mapped_column(String(8), nullable=False, default="long", server_default="long")
    average_cost: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    market_value: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), nullable=False, default=0
    )
    unrealized_pnl: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), nullable=False, default=0
    )
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    portfolio: Mapped["Portfolio"] = relationship(back_populates="positions")
    instrument: Mapped["Instrument"] = relationship(back_populates="positions")


class ModelVersion(Base, TimestampMixin):
    __tablename__ = "model_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    pod: Mapped[str] = mapped_column(String(128), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    training_data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    features: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    metrics: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    assumptions: Mapped[str | None] = mapped_column(Text)
    limitations: Mapped[str | None] = mapped_column(Text)
    approved_use: Mapped[str | None] = mapped_column(Text)
    prohibited_use: Mapped[str | None] = mapped_column(Text)
    shutdown_criteria: Mapped[str | None] = mapped_column(Text)

    recommendations: Mapped[list["ModelRecommendation"]] = relationship(
        back_populates="model_version"
    )

    __table_args__ = (
        Index("ix_model_versions_name_version", "name", "version", unique=True),
    )


class ModelRecommendation(Base, TimestampMixin):
    __tablename__ = "model_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("model_versions.id"), nullable=False, index=True
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    conviction_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    recommended_weight: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    time_horizon: Mapped[str | None] = mapped_column(String(64))
    thesis: Mapped[str | None] = mapped_column(Text)
    scores: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    evidence_summary: Mapped[str | None] = mapped_column(Text)

    model_version: Mapped["ModelVersion"] = relationship(
        back_populates="recommendations"
    )
    instrument: Mapped["Instrument"] = relationship(back_populates="recommendations")
    decisions: Mapped[list["HumanModelDecision"]] = relationship(
        back_populates="recommendation"
    )
    evidence_snapshots: Mapped[list["EvidenceSnapshot"]] = relationship(
        back_populates="recommendation"
    )


class Trade(Base, TimestampMixin):
    __tablename__ = "trades"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("portfolios.id"), nullable=False, index=True
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    recommendation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("model_recommendations.id"), index=True
    )
    trade_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    side: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=TradeStatus.PLANNED.value
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(24, 8), nullable=False)
    limit_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    executed_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    executed_price_base: Mapped[Decimal | None] = mapped_column(Numeric(18, 8))
    fees_base: Mapped[Decimal | None] = mapped_column(Numeric(18, 8))
    fees: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False, default=0)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    risk_notes: Mapped[str | None] = mapped_column(Text)
    pre_trade_risk_check_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("pre_trade_risk_checks.id"), index=True
    )
    risk_decision: Mapped[str | None] = mapped_column(String(32))
    risk_override_reason: Mapped[str | None] = mapped_column(Text)
    broker_reference: Mapped[str | None] = mapped_column(String(255))
    idempotency_key: Mapped[str | None] = mapped_column(String(128))

    portfolio: Mapped["Portfolio"] = relationship(back_populates="trades")
    instrument: Mapped["Instrument"] = relationship(back_populates="trades")

    __table_args__ = (
        Index(
            "uq_trades_portfolio_idempotency_key",
            "portfolio_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )


class RiskLimit(Base, TimestampMixin):
    __tablename__ = "risk_limits"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("portfolios.id"), index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    limit_type: Mapped[str] = mapped_column(String(64), nullable=False)
    threshold_value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    scope: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(
        String(32), nullable=False, default=RiskSeverity.WARNING.value
    )
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)
    notes: Mapped[str | None] = mapped_column(Text)

    portfolio: Mapped["Portfolio | None"] = relationship(back_populates="risk_limits")
    risk_checks: Mapped[list["RiskCheck"]] = relationship(back_populates="risk_limit")


class RiskCheck(Base, TimestampMixin):
    __tablename__ = "risk_checks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    risk_limit_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("risk_limits.id"), nullable=False, index=True
    )
    portfolio_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("portfolios.id"), index=True
    )
    recommendation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("model_recommendations.id"), index=True
    )
    trade_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("trades.id"), index=True
    )
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    observed_value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    passed: Mapped[bool] = mapped_column(nullable=False)
    message: Mapped[str | None] = mapped_column(Text)

    risk_limit: Mapped["RiskLimit"] = relationship(back_populates="risk_checks")


class StrategyPod(Base, TimestampMixin):
    __tablename__ = "strategy_pods"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    pod_category: Mapped[str] = mapped_column(
        String(32), nullable=False, default="alpha", index=True
    )
    live_scope: Mapped[str] = mapped_column(
        String(32), nullable=False, default="research"
    )
    mandate: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="research")
    lifecycle_stage: Mapped[str] = mapped_column(
        String(64), nullable=False, default="research"
    )
    capital_allocation_pct: Mapped[Decimal] = mapped_column(
        Numeric(8, 4), nullable=False, default=0
    )
    risk_budget_pct: Mapped[Decimal] = mapped_column(
        Numeric(8, 4), nullable=False, default=0
    )
    volatility_target_pct: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    max_drawdown_pct: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    turnover_ceiling_pct: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    approved_instruments: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    current_signals: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    evaluation: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    shutdown_criteria: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    snapshots: Mapped[list["StrategyPodSnapshot"]] = relationship(
        back_populates="strategy_pod"
    )

    __table_args__ = (
        Index("ix_strategy_pods_owner_code", "owner_user_id", "code", unique=True),
    )


class StrategyPodSnapshot(Base, TimestampMixin):
    __tablename__ = "strategy_pod_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    strategy_pod_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("strategy_pods.id"), nullable=False, index=True
    )
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    lifecycle_stage: Mapped[str] = mapped_column(String(64), nullable=False)
    capital_allocation_pct: Mapped[Decimal] = mapped_column(
        Numeric(8, 4), nullable=False
    )
    risk_budget_pct: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    current_signal_score: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    model_confidence: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False)
    allocation_recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    strategy_pod: Mapped["StrategyPod"] = relationship(back_populates="snapshots")

    __table_args__ = (
        Index(
            "ix_strategy_pod_snapshots_pod_captured", "strategy_pod_id", "captured_at"
        ),
    )


class RiskPolicyVersion(Base, TimestampMixin):
    __tablename__ = "risk_policy_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    effective_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    limits: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    hierarchy: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        Index("ix_risk_policy_versions_name_version", "name", "version", unique=True),
    )


class PreTradeRiskCheck(Base, TimestampMixin):
    __tablename__ = "pre_trade_risk_checks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("portfolios.id"), nullable=False, index=True
    )
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False)
    cash_impact: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    request_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    request_fingerprint: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    result_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    messages: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)

    __table_args__ = (
        Index("ix_pre_trade_risk_checks_owner_checked", "owner_user_id", "checked_at"),
    )


class PortfolioRiskSnapshot(Base, TimestampMixin):
    __tablename__ = "portfolio_risk_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("portfolios.id"), nullable=False, index=True
    )
    risk_policy_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("risk_policy_versions.id"), index=True
    )
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    nav: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    invested_value: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    gross_exposure_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    net_exposure_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    cash_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    top_position_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    top5_concentration_pct: Mapped[Decimal] = mapped_column(
        Numeric(10, 4), nullable=False
    )
    portfolio_volatility_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    beta_to_benchmark: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    max_drawdown_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    var_95_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    expected_shortfall_95_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    liquidity_days: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False)
    exposures: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    portfolio: Mapped["Portfolio"] = relationship(back_populates="risk_snapshots")

    __table_args__ = (
        Index(
            "ix_portfolio_risk_snapshots_portfolio_captured",
            "portfolio_id",
            "captured_at",
        ),
    )


class PositionRiskSnapshot(Base, TimestampMixin):
    __tablename__ = "position_risk_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_risk_snapshot_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("portfolio_risk_snapshots.id"), nullable=False, index=True
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("portfolios.id"), nullable=False, index=True
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    ticker: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_class: Mapped[str] = mapped_column(String(32), nullable=False)
    sector: Mapped[str | None] = mapped_column(String(128))
    quantity: Mapped[Decimal] = mapped_column(Numeric(24, 8), nullable=False)
    market_value: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    weight_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    volatility_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    beta_to_benchmark: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    liquidity_days: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    __table_args__ = (
        Index(
            "ix_position_risk_snapshots_snapshot_ticker",
            "portfolio_risk_snapshot_id",
            "ticker",
        ),
    )


class RiskMeasurement(Base, TimestampMixin):
    __tablename__ = "risk_measurements"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("portfolios.id"), nullable=False, index=True
    )
    portfolio_risk_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("portfolio_risk_snapshots.id"), index=True
    )
    measured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    measurement_type: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    value: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    threshold_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    passed: Mapped[bool] = mapped_column(nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_risk_measurements_portfolio_measured", "portfolio_id", "measured_at"),
    )


class StressScenario(Base, TimestampMixin):
    __tablename__ = "stress_scenarios"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    scenario_type: Mapped[str] = mapped_column(String(64), nullable=False)
    shocks: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    is_system: Mapped[bool] = mapped_column(nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text)


class StressTestResult(Base, TimestampMixin):
    __tablename__ = "stress_test_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("portfolios.id"), nullable=False, index=True
    )
    portfolio_risk_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("portfolio_risk_snapshots.id"), index=True
    )
    stress_scenario_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stress_scenarios.id"), index=True
    )
    run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    scenario_name: Mapped[str] = mapped_column(String(128), nullable=False)
    nav_before: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    nav_after: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    nav_impact_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    worst_positions: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    result_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_stress_test_results_portfolio_run", "portfolio_id", "run_at"),
    )


class EvidenceSnapshot(Base, TimestampMixin):
    __tablename__ = "evidence_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    recommendation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("model_recommendations.id"), index=True
    )
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_reference: Mapped[str | None] = mapped_column(String(512))
    as_of_date: Mapped[date | None] = mapped_column(Date)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    data_version: Mapped[str | None] = mapped_column(String(128))

    recommendation: Mapped["ModelRecommendation | None"] = relationship(
        back_populates="evidence_snapshots"
    )


class NewsPollRun(Base, TimestampMixin):
    """Audit trail for scheduled and manual news ingestion."""

    __tablename__ = "news_poll_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="running")
    trigger: Mapped[str] = mapped_column(
        String(32), nullable=False, default="scheduled"
    )
    target_scope: Mapped[str | None] = mapped_column(String(32), index=True)
    target_key: Mapped[str | None] = mapped_column(String(128), index=True)
    provider_calls: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    items_seen: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    items_created: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    items_updated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    interval_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=600)
    cache_hit: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    provider_plan: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    errors: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    notes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)

    __table_args__ = (
        Index("ix_news_poll_runs_started_at", "started_at"),
        Index(
            "ix_news_poll_runs_target_started",
            "target_scope",
            "target_key",
            "status",
            "started_at",
        ),
    )


class NewsItem(Base, TimestampMixin):
    """Normalized market news article, press release, or official filing notice."""

    __tablename__ = "news_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_id: Mapped[str] = mapped_column(String(512), nullable=False)
    source_name: Mapped[str | None] = mapped_column(String(255))
    title: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(String(2048))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    crawled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    jurisdiction: Mapped[str | None] = mapped_column(String(8))
    event_type: Mapped[str | None] = mapped_column(String(64))
    sentiment_label: Mapped[str | None] = mapped_column(String(32))
    sentiment_score: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    ticker_links: Mapped[list["NewsTickerLink"]] = relationship(
        back_populates="news_item", cascade="all, delete-orphan"
    )
    stars: Mapped[list["NewsItemStar"]] = relationship(
        back_populates="news_item", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("provider", "provider_id", name="uq_news_items_provider_id"),
        Index("ix_news_items_published_at", "published_at"),
        Index("ix_news_items_provider_published", "provider", "published_at"),
    )


class NewsTickerLink(Base, TimestampMixin):
    """Ticker-level index for news lookup without querying JSON arrays."""

    __tablename__ = "news_ticker_links"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    news_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("news_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ticker: Mapped[str] = mapped_column(String(32), nullable=False)
    instrument_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("instruments.id"), index=True
    )
    relevance_score: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    sentiment_label: Mapped[str | None] = mapped_column(String(32))
    sentiment_score: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))

    news_item: Mapped["NewsItem"] = relationship(back_populates="ticker_links")
    instrument: Mapped["Instrument | None"] = relationship()

    __table_args__ = (
        UniqueConstraint(
            "news_item_id", "ticker", name="uq_news_ticker_links_item_ticker"
        ),
        Index("ix_news_ticker_links_ticker", "ticker"),
    )


class NewsItemStar(Base, TimestampMixin):
    """User-saved news article."""

    __tablename__ = "news_item_stars"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    news_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("news_items.id", ondelete="CASCADE"), nullable=False, index=True
    )

    news_item: Mapped["NewsItem"] = relationship(back_populates="stars")

    __table_args__ = (
        UniqueConstraint(
            "owner_user_id",
            "news_item_id",
            name="uq_news_item_stars_owner_item",
        ),
        Index("ix_news_item_stars_owner_created", "owner_user_id", "created_at"),
    )


class TickerMemo(Base, TimestampMixin):
    __tablename__ = "ticker_memos"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    recommendation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("model_recommendations.id"), index=True
    )
    memo_date: Mapped[date] = mapped_column(Date, nullable=False)
    classification: Mapped[str] = mapped_column(String(64), nullable=False)
    time_horizon: Mapped[str | None] = mapped_column(String(64))
    executive_view: Mapped[str] = mapped_column(Text, nullable=False)
    thesis: Mapped[str] = mapped_column(Text, nullable=False)
    bull_case: Mapped[str | None] = mapped_column(Text)
    base_case: Mapped[str | None] = mapped_column(Text)
    bear_case: Mapped[str | None] = mapped_column(Text)
    thesis_breakers: Mapped[str | None] = mapped_column(Text)
    risk_assessment: Mapped[str | None] = mapped_column(Text)
    scores: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    data_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    model_version_label: Mapped[str | None] = mapped_column(String(128))

    instrument: Mapped["Instrument"] = relationship(back_populates="ticker_memos")


class TickerTriageRun(Base, TimestampMixin):
    """Persisted quick screen before full Ticker Analyst underwriting."""

    __tablename__ = "ticker_triage_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    market: Mapped[str] = mapped_column(String(16), nullable=False)
    research_priority: Mapped[str] = mapped_column(String(32), nullable=False)
    initial_view: Mapped[str] = mapped_column(String(32), nullable=False)
    triage_decision: Mapped[str] = mapped_column(String(32), nullable=False)
    action_label: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    conviction_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    composite_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    recommended_weight: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    top_drivers: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    top_blockers: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    why_now: Mapped[str] = mapped_column(Text, nullable=False)
    next_action: Mapped[str] = mapped_column(Text, nullable=False)
    warnings: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    source_reference: Mapped[str] = mapped_column(String(512), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    data_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    metrics: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    context: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    scorecard: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)

    instrument: Mapped["Instrument"] = relationship(back_populates="triage_runs")

    __table_args__ = (
        Index(
            "ix_ticker_triage_owner_instrument_generated",
            "owner_user_id",
            "instrument_id",
            "generated_at",
        ),
        Index("ix_ticker_triage_owner_generated", "owner_user_id", "generated_at"),
        Index("ix_ticker_triage_decision", "triage_decision"),
    )


class Opportunity(Base, TimestampMixin):
    __tablename__ = "opportunities"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    source_memo_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("ticker_memos.id"), index=True
    )
    source_recommendation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("model_recommendations.id"), index=True
    )
    strategy_pod_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("strategy_pods.id"), index=True
    )
    pre_trade_risk_check_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("pre_trade_risk_checks.id"), index=True
    )
    discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="discovered"
    )
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    thesis: Mapped[str] = mapped_column(Text, nullable=False)
    research_question: Mapped[str | None] = mapped_column(Text)
    next_action: Mapped[str | None] = mapped_column(Text)
    time_horizon: Mapped[str | None] = mapped_column(String(64))
    conviction_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    expected_edge_pct: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    target_weight: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    review_by: Mapped[date | None] = mapped_column(Date)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)
    discovery_evidence: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    status_history: Mapped[list[dict]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(128))

    instrument: Mapped["Instrument"] = relationship()
    source_memo: Mapped["TickerMemo | None"] = relationship(
        foreign_keys=[source_memo_id]
    )
    source_recommendation: Mapped["ModelRecommendation | None"] = relationship(
        foreign_keys=[source_recommendation_id]
    )
    strategy_pod: Mapped["StrategyPod | None"] = relationship(
        foreign_keys=[strategy_pod_id]
    )
    pre_trade_risk_check: Mapped["PreTradeRiskCheck | None"] = relationship(
        foreign_keys=[pre_trade_risk_check_id]
    )

    __table_args__ = (
        UniqueConstraint(
            "owner_user_id",
            "source_memo_id",
            name="uq_opportunities_owner_source_memo",
        ),
        Index(
            "uq_opportunities_owner_idempotency_key",
            "owner_user_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
        Index("ix_opportunities_owner_status", "owner_user_id", "status"),
        Index("ix_opportunities_owner_priority", "owner_user_id", "priority"),
    )


class HumanModelDecision(Base, TimestampMixin):
    __tablename__ = "human_model_decisions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    recommendation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("model_recommendations.id"), nullable=False, index=True
    )
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    selected_action: Mapped[str | None] = mapped_column(String(32))
    selected_weight: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    reviewer: Mapped[str | None] = mapped_column(String(128))
    outcome_notes: Mapped[str | None] = mapped_column(Text)

    recommendation: Mapped["ModelRecommendation"] = relationship(
        back_populates="decisions"
    )


class MarketPriceBar(Base, TimestampMixin):
    __tablename__ = "market_price_bars"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    bar_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    open_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    high_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    low_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    close_price: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    adjusted_close_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    volume: Mapped[int | None] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    instrument: Mapped["Instrument"] = relationship(back_populates="market_price_bars")

    __table_args__ = (
        UniqueConstraint(
            "instrument_id",
            "bar_date",
            "source",
            name="uq_market_price_bars_instrument_date_source",
        ),
        Index("ix_market_price_bars_instrument_date", "instrument_id", "bar_date"),
    )


class TickerFeatureSnapshot(Base, TimestampMixin):
    __tablename__ = "ticker_feature_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    feature_version: Mapped[str] = mapped_column(String(64), nullable=False)
    source_reference: Mapped[str | None] = mapped_column(String(512))
    features: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    quality_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))

    instrument: Mapped["Instrument"] = relationship(back_populates="feature_snapshots")

    __table_args__ = (
        UniqueConstraint(
            "instrument_id",
            "as_of_date",
            "feature_version",
            name="uq_ticker_feature_snapshots_instrument_date_version",
        ),
        Index(
            "ix_ticker_feature_snapshots_instrument_date", "instrument_id", "as_of_date"
        ),
    )


class TickerTrainingLabel(Base, TimestampMixin):
    __tablename__ = "ticker_training_labels"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    benchmark_instrument_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("instruments.id"), index=True
    )
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    forward_return_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    benchmark_forward_return_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    relative_return_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    max_drawdown_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    realized_volatility_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    label_version: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    instrument: Mapped["Instrument"] = relationship(
        back_populates="training_labels",
        foreign_keys=[instrument_id],
    )
    benchmark_instrument: Mapped["Instrument | None"] = relationship(
        foreign_keys=[benchmark_instrument_id],
    )

    __table_args__ = (
        UniqueConstraint(
            "instrument_id",
            "benchmark_instrument_id",
            "as_of_date",
            "horizon_days",
            "label_version",
            "source",
            name="uq_ticker_training_labels_identity",
        ),
        Index(
            "ix_ticker_training_labels_instrument_date", "instrument_id", "as_of_date"
        ),
    )


class InstrumentQuote(Base, TimestampMixin):
    """Latest live mark for an instrument. One row per instrument, updated in
    place on every price refresh cycle. All modules that display or mark
    prices read from this table instead of calling providers directly."""

    __tablename__ = "instrument_quotes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, unique=True, index=True
    )
    price: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    previous_close: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    change_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    day_open: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    day_high: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    day_low: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    volume: Mapped[int | None] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_stale: Mapped[bool] = mapped_column(nullable=False, default=False)
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    instrument: Mapped["Instrument"] = relationship(back_populates="quote")


class RadarUniverseMember(Base, TimestampMixin):
    """Fund-level monitored universe member used by Market Radar.

    The catalog is deliberately separate from the live book: a ticker can be
    monitored here before anyone owns it or has typed it into Ticker Analyst.
    """

    __tablename__ = "radar_universe_members"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ticker: Mapped[str] = mapped_column(
        String(32), nullable=False, unique=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    jurisdiction: Mapped[str] = mapped_column(String(8), nullable=False)
    sector: Mapped[str | None] = mapped_column(String(128))
    industry: Mapped[str | None] = mapped_column(String(128))
    asset_class: Mapped[str] = mapped_column(
        String(32), nullable=False, default="equity"
    )
    exchange: Mapped[str | None] = mapped_column(String(64))
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    source_rank: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)
    always_watched: Mapped[bool] = mapped_column(nullable=False, default=False)
    liquidity_rank: Mapped[int | None] = mapped_column(Integer)
    avg_dollar_volume: Mapped[Decimal | None] = mapped_column(Numeric(24, 4))
    member_metadata: Mapped[dict] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )
    last_synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    __table_args__ = (
        Index(
            "ix_radar_universe_active_jurisdiction",
            "is_active",
            "jurisdiction",
        ),
        Index(
            "ix_radar_universe_industry",
            "jurisdiction",
            "sector",
            "industry",
        ),
    )


class RadarHistoryPreparation(Base, TimestampMixin):
    """Durable data-preparation progress, independent of trading priority."""

    __tablename__ = "radar_history_preparation"

    ticker: Mapped[str] = mapped_column(String(32), primary_key=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bar_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_bar_date: Mapped[date | None] = mapped_column(Date)
    last_error: Mapped[str | None] = mapped_column(String(64))

    __table_args__ = (Index("ix_radar_history_due", "next_attempt_at", "last_attempt_at"),)


class FxRate(Base, TimestampMixin):
    """Latest FX rate for a currency pair. Refreshed on the same schedule as
    instrument quotes. Rate is quote_currency per 1 base_currency
    (e.g. USD/NGN = 1363.18 means 1 USD = 1363.18 NGN)."""

    __tablename__ = "fx_rates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    base_currency: Mapped[str] = mapped_column(String(3), nullable=False)
    quote_currency: Mapped[str] = mapped_column(String(3), nullable=False)
    rate: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_stale: Mapped[bool] = mapped_column(nullable=False, default=False)
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    __table_args__ = (
        UniqueConstraint(
            "base_currency",
            "quote_currency",
            name="uq_fx_rates_base_quote",
        ),
        Index("ix_fx_rates_base_quote", "base_currency", "quote_currency"),
    )


class PriceRefreshRun(Base, TimestampMixin):
    """Audit trail of price refresh cycles, surfaced in Administration."""

    __tablename__ = "price_refresh_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="running")
    ticker_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    success_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    positions_marked: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    interval_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    errors: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)

    __table_args__ = (Index("ix_price_refresh_runs_started_at", "started_at"),)


class RadarRun(Base, TimestampMixin):
    """Audit trail for jurisdiction-aware market radar scans."""

    __tablename__ = "radar_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="running")
    triggered_by_user_id: Mapped[str | None] = mapped_column(String(64), index=True)
    jurisdictions_requested: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    jurisdictions_scanned: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    jurisdictions_skipped: Mapped[list[dict]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    vendor_calls: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cache_hits: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    catalog_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    working_set_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    flagged_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    promoted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    promotion_owner_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    errors: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    notes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)

    snapshots: Mapped[list["RadarSnapshot"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_radar_runs_started_at", "started_at"),)


class RadarSnapshot(Base, TimestampMixin):
    """One radar observation for a ticker within a scan run."""

    __tablename__ = "radar_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("radar_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ticker: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    jurisdiction: Mapped[str] = mapped_column(String(8), nullable=False)
    sector: Mapped[str | None] = mapped_column(String(128))
    industry: Mapped[str | None] = mapped_column(String(128))
    asset_class: Mapped[str] = mapped_column(
        String(32), nullable=False, default="equity"
    )
    exchange: Mapped[str | None] = mapped_column(String(64))
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    always_watched: Mapped[bool] = mapped_column(nullable=False, default=False)
    in_working_set: Mapped[bool] = mapped_column(nullable=False, default=False)
    price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    previous_close: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    change_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    volume: Mapped[int | None] = mapped_column(BigInteger)
    avg_volume: Mapped[int | None] = mapped_column(BigInteger)
    volume_ratio: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    anomaly_score: Mapped[Decimal] = mapped_column(
        Numeric(10, 4), nullable=False, default=Decimal("0")
    )
    flags: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    evidence: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    sparkline: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_as_of: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    carried_forward: Mapped[bool] = mapped_column(nullable=False, default=False)
    stale_reason: Mapped[str | None] = mapped_column(String(255))
    radar_priority: Mapped[str | None] = mapped_column(String(4))
    priority_score: Mapped[Decimal] = mapped_column(
        Numeric(10, 4), nullable=False, default=Decimal("0")
    )
    auto_promote: Mapped[bool] = mapped_column(nullable=False, default=False)

    run: Mapped["RadarRun"] = relationship(back_populates="snapshots")

    __table_args__ = (
        Index("ix_radar_snapshots_run_score", "run_id", "anomaly_score"),
        Index("ix_radar_snapshots_run_jurisdiction", "run_id", "jurisdiction"),
    )


class RadarWatchlistItem(Base, TimestampMixin):
    """Operator-curated names. Membership is manual; radar always watches them."""

    __tablename__ = "radar_watchlist_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    ticker: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    jurisdiction: Mapped[str] = mapped_column(String(8), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        UniqueConstraint(
            "owner_user_id",
            "ticker",
            name="uq_radar_watchlist_owner_ticker",
        ),
        Index("ix_radar_watchlist_owner_added", "owner_user_id", "created_at"),
    )


class BacktestRun(Base, TimestampMixin):
    """Persisted walk-forward backtest run. Periods and parameters are stored
    so results are reproducible and comparable across research iterations."""

    __tablename__ = "backtest_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    parameters: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    rebalance_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cumulative_return_pct: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False, default=Decimal("0")
    )
    benchmark_return_pct: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    alpha_pct: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    annualized_return_pct: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False, default=Decimal("0")
    )
    annualized_volatility_pct: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False, default=Decimal("0")
    )
    sharpe_ratio: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False, default=Decimal("0")
    )
    max_drawdown_pct: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False, default=Decimal("0")
    )
    hit_rate_pct: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False, default=Decimal("0")
    )
    turnover_pct: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False, default=Decimal("0")
    )
    cost_drag_pct: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False, default=Decimal("0")
    )
    regime_filter_applied: Mapped[bool] = mapped_column(nullable=False, default=False)
    skipped_by_regime: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    periods: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    warnings: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)

    __table_args__ = (
        Index("ix_backtest_runs_owner_created", "owner_user_id", "created_at"),
    )


class ResearchExperiment(Base, TimestampMixin):
    """Tracked research trial. One row per pipeline run, training run, backtest,
    or regime fit so research history is auditable and comparable."""

    __tablename__ = "research_experiments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    experiment_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    hypothesis: Mapped[str] = mapped_column(Text, nullable=False)
    parameters: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    metrics: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    primary_metric: Mapped[str | None] = mapped_column(String(128))
    primary_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 4))
    model_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("model_versions.id"), index=True
    )
    backtest_run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("backtest_runs.id"), index=True
    )

    __table_args__ = (
        Index("ix_research_experiments_owner_created", "owner_user_id", "created_at"),
    )


class ResearchNote(Base, TimestampMixin):
    """Lab notebook entry. Markdown research notes optionally linked to a
    tracked experiment."""

    __tablename__ = "research_notes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    experiment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("research_experiments.id"), index=True
    )

    __table_args__ = (
        Index("ix_research_notes_owner_created", "owner_user_id", "created_at"),
    )


class SystemLogEntry(Base, TimestampMixin):
    __tablename__ = "system_log_entries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[str | None] = mapped_column(String(64), index=True)
    level: Mapped[str] = mapped_column(String(16), nullable=False, default="info")
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    event: Mapped[str] = mapped_column(String(128), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    context: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_system_log_entries_owner_created", "owner_user_id", "created_at"),
        Index("ix_system_log_entries_category_created", "category", "created_at"),
    )


class InvestMarketBoardItem(Base, TimestampMixin):
    __tablename__ = "invest_market_board_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ticker: Mapped[str] = mapped_column(String(32), nullable=False)
    label: Mapped[str] = mapped_column(String(96), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    market: Mapped[str] = mapped_column(String(8), nullable=False)
    board_group: Mapped[str] = mapped_column(String(64), nullable=False)
    group_title: Mapped[str] = mapped_column(String(128), nullable=False)
    group_description: Mapped[str] = mapped_column(Text, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    asset_class: Mapped[str] = mapped_column(String(32), nullable=False)
    exchange: Mapped[str | None] = mapped_column(String(64))
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    sector: Mapped[str | None] = mapped_column(String(128))
    source: Mapped[str] = mapped_column(
        String(64), nullable=False, default="board_rule"
    )
    source_as_of: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_metadata: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    __table_args__ = (
        UniqueConstraint("ticker", name="uq_invest_market_board_items_ticker"),
        Index("ix_invest_market_board_items_ticker", "ticker"),
        Index(
            "ix_invest_market_board_active_order",
            "is_active",
            "market",
            "board_group",
            "display_order",
        ),
    )


class InvestSetting(Base, TimestampMixin):
    __tablename__ = "invest_settings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    key: Mapped[str] = mapped_column(String(128), nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    __table_args__ = (
        UniqueConstraint("key", name="uq_invest_settings_key"),
        Index("ix_invest_settings_key_active", "key", "is_active"),
    )


class InvestFixedIncomeProduct(Base, TimestampMixin):
    __tablename__ = "invest_fixed_income_products"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ticker: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    market: Mapped[str] = mapped_column(String(8), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    issuer: Mapped[str] = mapped_column(String(255), nullable=False)
    instrument_type: Mapped[str] = mapped_column(String(64), nullable=False)
    tenor: Mapped[str] = mapped_column(String(64), nullable=False)
    maturity_date: Mapped[date | None] = mapped_column(Date)
    maturity_days: Mapped[int | None] = mapped_column(Integer)
    indicative_yield_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    coupon_rate_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    coupon_frequency_per_year: Mapped[int] = mapped_column(Integer, nullable=False)
    settlement_days: Mapped[int] = mapped_column(Integer, nullable=False)
    minimum_order_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), nullable=False
    )
    face_value_increment: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), nullable=False
    )
    liquidity: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(64), nullable=False)
    expected_payout: Mapped[str] = mapped_column(Text, nullable=False)
    trade_status: Mapped[str] = mapped_column(String(32), nullable=False)
    asset_class: Mapped[str] = mapped_column(String(32), nullable=False)
    exchange: Mapped[str | None] = mapped_column(String(64))
    proxy_ticker: Mapped[str | None] = mapped_column(String(32))
    proxy_label: Mapped[str | None] = mapped_column(String(128))
    retail_notes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    day_count_convention: Mapped[str] = mapped_column(
        String(32), nullable=False, default="ACT/365"
    )
    compounding_basis: Mapped[str] = mapped_column(
        String(32), nullable=False, default="simple"
    )
    quote_source: Mapped[str] = mapped_column(
        String(64), nullable=False, default="model_seed"
    )
    provider_security_id: Mapped[str | None] = mapped_column(String(128))
    source_as_of: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    quotes: Mapped[list["InvestFixedIncomeQuote"]] = relationship(
        back_populates="product"
    )

    __table_args__ = (
        UniqueConstraint("ticker", name="uq_invest_fixed_income_products_ticker"),
        Index("ix_invest_fixed_income_products_ticker", "ticker"),
        Index(
            "ix_invest_fixed_income_products_active_market",
            "is_active",
            "market",
            "instrument_type",
        ),
        Index(
            "ix_invest_fixed_income_products_provider_security",
            "quote_source",
            "provider_security_id",
        ),
    )


class InvestFixedIncomeQuote(Base, TimestampMixin):
    __tablename__ = "invest_fixed_income_quotes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("invest_fixed_income_products.id"), nullable=False, index=True
    )
    yield_to_maturity_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    clean_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    accrued_interest: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    dirty_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    settlement_date: Mapped[date | None] = mapped_column(Date)
    maturity_date: Mapped[date | None] = mapped_column(Date)
    days_to_maturity: Mapped[int | None] = mapped_column(Integer)
    next_coupon_date: Mapped[date | None] = mapped_column(Date)
    face_value_increment: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    quote_status: Mapped[str] = mapped_column(String(32), nullable=False)
    quote_provider: Mapped[str] = mapped_column(
        String(64), nullable=False, default="internal_model"
    )
    quote_quality: Mapped[str] = mapped_column(
        String(32), nullable=False, default="seed_model"
    )
    quote_type: Mapped[str] = mapped_column(String(32), nullable=False, default="model")
    provider_security_id: Mapped[str | None] = mapped_column(String(128))
    bid_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    ask_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    mid_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    last_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    bid_yield_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    ask_yield_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    mid_yield_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    last_yield_pct: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    source_as_of: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    stale_after: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    assumptions: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    product: Mapped["InvestFixedIncomeProduct"] = relationship(back_populates="quotes")

    __table_args__ = (
        Index(
            "ix_invest_fixed_income_quotes_product_asof",
            "product_id",
            "source_as_of",
        ),
        Index("ix_invest_fixed_income_quotes_stale_after", "stale_after"),
        Index(
            "ix_invest_fixed_income_quotes_provider_quality",
            "quote_provider",
            "quote_quality",
        ),
    )


class InvestYieldCurve(Base, TimestampMixin):
    __tablename__ = "invest_yield_curves"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    market: Mapped[str] = mapped_column(String(8), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    curve_date: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_: Mapped[dict] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )

    points: Mapped[list["InvestYieldCurvePoint"]] = relationship(back_populates="curve")

    __table_args__ = (
        UniqueConstraint(
            "market",
            "currency",
            "curve_date",
            "source",
            name="uq_invest_yield_curve_market_date_source",
        ),
        Index("ix_invest_yield_curves_market_date", "market", "curve_date"),
    )


class InvestYieldCurvePoint(Base, TimestampMixin):
    __tablename__ = "invest_yield_curve_points"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    curve_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("invest_yield_curves.id"), nullable=False, index=True
    )
    tenor: Mapped[str] = mapped_column(String(32), nullable=False)
    days_to_maturity: Mapped[int] = mapped_column(Integer, nullable=False)
    yield_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)

    curve: Mapped["InvestYieldCurve"] = relationship(back_populates="points")

    __table_args__ = (
        UniqueConstraint(
            "curve_id",
            "tenor",
            name="uq_invest_yield_curve_points_curve_tenor",
        ),
    )


class RetailAccount(Base, TimestampMixin):
    """Pease Invest brokerage account. Separate book from Capital portfolios."""

    __tablename__ = "invest_accounts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    account_number: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    broker_provider: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PAPER"
    )
    broker_account_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    base_currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    realized_pnl: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), nullable=False, default=Decimal("0"), server_default="0"
    )
    trading_mode: Mapped[str] = mapped_column(
        String(16), nullable=False, default="manual", server_default="manual"
    )
    reserved_cash: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), nullable=False, default=Decimal("0"), server_default="0"
    )
    high_water_equity: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    max_drawdown_pct: Mapped[Decimal] = mapped_column(
        Numeric(12, 6), nullable=False, default=Decimal("0"), server_default="0"
    )
    automation_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="idle", server_default="idle"
    )
    halt_reason: Mapped[str | None] = mapped_column(Text)
    last_cycle_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    automation_blockers: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )

    orders: Mapped[list["RetailOrder"]] = relationship(back_populates="account")
    positions: Mapped[list["RetailPosition"]] = relationship(back_populates="account")
    transactions: Mapped[list["RetailTransaction"]] = relationship(
        back_populates="account"
    )

    __table_args__ = (
        Index("ix_invest_accounts_user_id", "user_id"),
        Index("ix_invest_accounts_broker", "broker_provider", "broker_account_id"),
        CheckConstraint(
            "trading_mode IN ('manual','automatic')",
            name="ck_invest_account_trading_mode",
        ),
        CheckConstraint(
            "automation_status IN ('idle','running','paused','halted')",
            name="ck_invest_account_automation_status",
        ),
        CheckConstraint("reserved_cash >= 0", name="ck_invest_account_reserved_cash"),
    )


class RetailOrder(Base, TimestampMixin):
    __tablename__ = "invest_orders"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("invest_accounts.id"), nullable=False, index=True
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    side: Mapped[str] = mapped_column(String(8), nullable=False)
    order_type: Mapped[str] = mapped_column(
        String(16), nullable=False, default="market"
    )
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(24, 8))
    notional: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    limit_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="SUBMITTED")
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    filled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    average_fill_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    filled_quantity: Mapped[Decimal | None] = mapped_column(Numeric(24, 8))
    broker_provider: Mapped[str] = mapped_column(String(32), nullable=False)
    broker_order_id: Mapped[str] = mapped_column(String(64), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(128))
    reject_reason: Mapped[str | None] = mapped_column(Text)
    warnings: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    origin: Mapped[str] = mapped_column(
        String(16), nullable=False, default="manual", server_default="manual"
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    account: Mapped["RetailAccount"] = relationship(back_populates="orders")
    instrument: Mapped["Instrument"] = relationship()

    __table_args__ = (
        Index("ix_invest_orders_account_submitted", "account_id", "submitted_at"),
        UniqueConstraint(
            "broker_provider", "broker_order_id", name="uq_invest_broker_order"
        ),
        Index(
            "uq_invest_orders_account_idempotency_key",
            "account_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )


class RetailPosition(Base, TimestampMixin):
    __tablename__ = "invest_positions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("invest_accounts.id"), nullable=False, index=True
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(24, 8), nullable=False)
    reserved_quantity: Mapped[Decimal] = mapped_column(Numeric(24, 8), nullable=False, default=0, server_default="0")
    average_cost: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    cost_basis: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    realized_pnl: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), nullable=False, default=0
    )

    account: Mapped["RetailAccount"] = relationship(back_populates="positions")
    instrument: Mapped["Instrument"] = relationship()

    __table_args__ = (
        UniqueConstraint(
            "account_id", "instrument_id", name="uq_invest_position_instrument"
        ),
        CheckConstraint("reserved_quantity >= 0", name="ck_invest_position_reserved_quantity"),
    )


class RetailTransaction(Base, TimestampMixin):
    __tablename__ = "invest_transactions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("invest_accounts.id"), nullable=False, index=True
    )
    entry_type: Mapped[str] = mapped_column(String(32), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    instrument_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("instruments.id"), index=True
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="paper")
    broker_reference: Mapped[str | None] = mapped_column(String(128))
    idempotency_key: Mapped[str | None] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text)

    account: Mapped["RetailAccount"] = relationship(back_populates="transactions")
    instrument: Mapped["Instrument | None"] = relationship()

    __table_args__ = (
        Index("ix_invest_transactions_account_occurred", "account_id", "occurred_at"),
        Index(
            "uq_invest_transactions_account_idempotency_key",
            "account_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )


class RetailWatchlistItem(Base, TimestampMixin):
    __tablename__ = "invest_watchlist_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    instrument_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instruments.id"), nullable=False, index=True
    )
    notes: Mapped[str | None] = mapped_column(Text)
    date_added: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    instrument: Mapped["Instrument"] = relationship()

    __table_args__ = (
        UniqueConstraint(
            "user_id", "instrument_id", name="uq_invest_watchlist_instrument"
        ),
    )


from app.models.paper_fund import PaperCycleEvent, PaperEquitySnapshot, PaperFundRun, PaperOrder, WorkerHeartbeat  # noqa: E402,F401
from app.models.fx import FxAccount, FxDailyMark, FxMinute, FxPracticeSession, FxTrade  # noqa: E402,F401
from app.models.invest_automation import InvestManagedOrder  # noqa: E402,F401
