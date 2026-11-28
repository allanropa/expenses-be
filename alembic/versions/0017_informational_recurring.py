"""Restore an independent informational recurring marker."""
from alembic import op
import sqlalchemy as sa

revision = "0017_info_recurring"
down_revision = "0016_budget_flag"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("financial_transactions", sa.Column("is_recurring", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    op.drop_column("financial_transactions", "is_recurring")
