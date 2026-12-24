"""Latest fully valued paper equity and executable prices per Lagos day."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "202612230001"
down_revision = "202612220002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("fx_daily_marks",
        sa.Column("owner_id", sa.String(128), sa.ForeignKey("fx_paper_accounts.owner_id"), primary_key=True),
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("as_of", sa.DateTime(timezone=True), nullable=False),
        sa.Column("balance", sa.Numeric(18, 2), nullable=False),
        sa.Column("equity", sa.Numeric(18, 2), nullable=False),
        sa.Column("marks", JSONB, nullable=False))


def downgrade():
    op.drop_table("fx_daily_marks")
