"""FX mode, entry and exit evidence, and shared minute observations."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "202612220002"
down_revision = "202612220001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("fx_paper_accounts", sa.Column("trading_mode", sa.String(12), nullable=False, server_default="manual"))
    op.add_column("fx_paper_accounts", sa.Column("last_cycle_at", sa.DateTime(timezone=True)))
    op.add_column("fx_paper_accounts", sa.Column("diagnostics", JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")))
    op.create_check_constraint("ck_fx_mode", "fx_paper_accounts", "trading_mode IN ('automatic','manual')")
    op.add_column("fx_paper_trades", sa.Column("origin", sa.String(12), nullable=False, server_default="manual"))
    op.add_column("fx_paper_trades", sa.Column("stop_price", sa.Numeric(20, 8)))
    op.add_column("fx_paper_trades", sa.Column("target_price", sa.Numeric(20, 8)))
    op.add_column("fx_paper_trades", sa.Column("exit_reason", sa.String(32)))
    op.add_column("fx_paper_trades", sa.Column("exit_usd_rate", sa.Numeric(24, 12)))
    op.add_column("fx_paper_trades", sa.Column("signal", JSONB))
    op.create_check_constraint("ck_fx_auto_plan", "fx_paper_trades",
        "origin = 'manual' OR (origin = 'automatic' AND stop_price IS NOT NULL AND target_price IS NOT NULL "
        "AND stop_price > 0 AND target_price > 0 AND ((side = 'long' AND stop_price < entry AND entry < target_price) "
        "OR (side = 'short' AND target_price < entry AND entry < stop_price)))")
    op.create_table("fx_minute_marks", sa.Column("minute", sa.DateTime(timezone=True), primary_key=True),
                    sa.Column("prices", JSONB, nullable=False))


def downgrade():
    op.drop_table("fx_minute_marks")
    op.drop_constraint("ck_fx_auto_plan", "fx_paper_trades", type_="check")
    for name in ("origin", "stop_price", "target_price", "exit_reason", "exit_usd_rate", "signal"):
        op.drop_column("fx_paper_trades", name)
    op.drop_constraint("ck_fx_mode", "fx_paper_accounts", type_="check")
    for name in ("trading_mode", "last_cycle_at", "diagnostics"):
        op.drop_column("fx_paper_accounts", name)

