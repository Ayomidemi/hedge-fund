"""Isolated USD paper FX accounts and trade history."""
from alembic import op
import sqlalchemy as sa

revision = "202612220001"
down_revision = "202610190002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("fx_paper_accounts",
        sa.Column("owner_id", sa.String(128), primary_key=True),
        sa.Column("starting_cash", sa.Numeric(18, 2), nullable=False),
    )
    op.create_table("fx_paper_trades",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("owner_id", sa.String(128), sa.ForeignKey("fx_paper_accounts.owner_id"), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("pair", sa.String(6), nullable=False),
        sa.Column("side", sa.String(5), nullable=False),
        sa.Column("units", sa.Integer(), nullable=False),
        sa.Column("entry", sa.Numeric(20, 8), nullable=False),
        sa.Column("entry_source", sa.String(16), nullable=False),
        sa.Column("entry_as_of", sa.DateTime(timezone=True), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("exit_price", sa.Numeric(20, 8)),
        sa.Column("exit_source", sa.String(16)),
        sa.Column("exit_as_of", sa.DateTime(timezone=True)),
        sa.Column("closed_at", sa.DateTime(timezone=True)),
        sa.Column("realized_usd", sa.Numeric(18, 2)),
        sa.UniqueConstraint("owner_id", "request_id", name="uq_fx_request"),
        sa.CheckConstraint("side IN ('long','short') AND units > 0 AND entry > 0", name="ck_fx_entry"),
        sa.CheckConstraint(
            "(closed_at IS NULL AND exit_price IS NULL AND realized_usd IS NULL AND exit_source IS NULL AND exit_as_of IS NULL)"
            " OR (closed_at >= opened_at AND closed_at IS NOT NULL AND exit_price IS NOT NULL AND exit_price > 0"
            " AND realized_usd IS NOT NULL AND exit_source IS NOT NULL AND exit_as_of IS NOT NULL)",
            name="ck_fx_close",
        ),
    )
    op.create_index("uq_fx_position", "fx_paper_trades", ["owner_id", "pair"],
                    unique=True, postgresql_where=sa.text("closed_at IS NULL"))
    op.create_index("ix_fx_history", "fx_paper_trades", ["owner_id", "closed_at"])


def downgrade():
    op.drop_table("fx_paper_trades")
    op.drop_table("fx_paper_accounts")
