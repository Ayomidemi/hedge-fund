"""Independent, fully funded paper FX positions. Closed rows are the cash ledger."""
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base


class FxAccount(Base):
    __tablename__ = "fx_paper_accounts"
    owner_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    starting_cash: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    trading_mode: Mapped[str] = mapped_column(String(12), server_default="manual")
    last_cycle_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    diagnostics: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    __table_args__ = (CheckConstraint("trading_mode IN ('automatic','manual')", name="ck_fx_mode"),)


class FxDailyMark(Base):
    __tablename__ = "fx_daily_marks"
    owner_id: Mapped[str] = mapped_column(ForeignKey("fx_paper_accounts.owner_id"), primary_key=True)
    day: Mapped[date] = mapped_column(primary_key=True)
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    balance: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    equity: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    marks: Mapped[dict] = mapped_column(JSONB)


class FxMinute(Base):
    __tablename__ = "fx_minute_marks"
    minute: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    prices: Mapped[dict] = mapped_column(JSONB)


class FxTrade(Base):
    __tablename__ = "fx_paper_trades"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[str] = mapped_column(ForeignKey("fx_paper_accounts.owner_id"))
    request_id: Mapped[UUID]
    origin: Mapped[str] = mapped_column(String(12), server_default="manual")
    stop_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    target_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    exit_reason: Mapped[str | None] = mapped_column(String(32))
    exit_usd_rate: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    signal: Mapped[dict | None] = mapped_column(JSONB)
    pair: Mapped[str] = mapped_column(String(6))
    side: Mapped[str] = mapped_column(String(5))
    units: Mapped[int]
    entry: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    entry_source: Mapped[str] = mapped_column(String(16))
    entry_as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    exit_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    exit_source: Mapped[str | None] = mapped_column(String(16))
    exit_as_of: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    realized_usd: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))

    __table_args__ = (
        CheckConstraint("origin = 'manual' OR (origin = 'automatic' AND stop_price IS NOT NULL AND target_price IS NOT NULL "
            "AND stop_price > 0 AND target_price > 0 AND ((side = 'long' AND stop_price < entry AND entry < target_price) "
            "OR (side = 'short' AND target_price < entry AND entry < stop_price)))", name="ck_fx_auto_plan"),
        UniqueConstraint("owner_id", "request_id", name="uq_fx_request"),
        Index("uq_fx_position", "owner_id", "pair", unique=True, postgresql_where=text("closed_at IS NULL")),
        Index("ix_fx_history", "owner_id", "closed_at"),
        CheckConstraint("side IN ('long','short') AND units > 0 AND entry > 0", name="ck_fx_entry"),
        CheckConstraint(
            "(closed_at IS NULL AND exit_price IS NULL AND realized_usd IS NULL AND exit_source IS NULL AND exit_as_of IS NULL)"
            " OR (closed_at >= opened_at AND closed_at IS NOT NULL AND exit_price IS NOT NULL AND exit_price > 0"
            " AND realized_usd IS NOT NULL AND exit_source IS NOT NULL AND exit_as_of IS NOT NULL)",
            name="ck_fx_close",
        ),
    )


class FxPracticeSession(Base):
    __tablename__ = "fx_practice_sessions"
    owner_id: Mapped[str] = mapped_column(ForeignKey("fx_paper_accounts.owner_id"), primary_key=True)
    day: Mapped[date] = mapped_column(primary_key=True)
    finished: Mapped[bool]
    journal: Mapped[dict] = mapped_column(JSONB)
