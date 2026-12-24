"""New York observation journal, separate from the trading ledger."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "202612230002"
down_revision = "202612230001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "fx_practice_sessions",
        sa.Column("owner_id", sa.String(128), sa.ForeignKey("fx_paper_accounts.owner_id"), primary_key=True),
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("finished", sa.Boolean(), nullable=False),
        sa.Column("journal", JSONB, nullable=False),
    )


def downgrade():
    op.drop_table("fx_practice_sessions")

