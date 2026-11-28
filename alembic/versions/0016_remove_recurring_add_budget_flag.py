"""Replace recurring transactions with a budget inclusion flag."""
from alembic import op
import sqlalchemy as sa
revision = "0016_remove_recurring_add_budget_flag"
down_revision = "0015_recurring_cards"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("financial_transactions", sa.Column("counts_toward_budget", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.execute("UPDATE financial_transactions SET counts_toward_budget = NOT is_recurring")
    op.drop_index("ix_financial_transactions_is_recurring", table_name="financial_transactions")
    op.drop_column("financial_transactions", "is_recurring")
    op.drop_table("recurring_payments")

def downgrade():
    raise NotImplementedError("Recurring payments cannot be restored automatically")
