"""Allow at least 125 characters in bounded string columns."""
from alembic import op
import sqlalchemy as sa

revision = "0019_string_lengths"
down_revision = "0018_recurring_list"
branch_labels = None
depends_on = None

# Snapshot of the old lengths, kept independent of the current ORM models.
OLD_LENGTHS = {
    "account_movements": {"currency": 3},
    "accounts": {"name": 120, "account_type": 16, "currency": 3},
    "alembic_version": {"version_num": 32},
    "alerts": {"alert_type": 32},
    "auth_sessions": {"token_hash": 64},
    "budgets": {"name": 120, "budget_type": 16, "currency": 3, "period_type": 16, "scope": 16, "spending_type": 8},
    "card_charges": {"charge_type": 24, "currency": 3},
    "card_currencies": {"currency": 3},
    "card_movements": {"currency": 3},
    "card_payments": {"obligation_currency": 3, "source_currency": 3, "fee_currency": 3},
    "categories": {"name": 80, "kind": 16},
    "credit_cards": {"name": 120, "issuing_bank": 120},
    "credit_purchases": {"currency": 3, "financing_method": 16, "status": 16},
    "financial_operations": {"operation_type": 24, "status": 16},
    "financial_transactions": {
        "transaction_type": 8, "currency": 3, "status": 16, "payment_method": 8,
        "original_currency": 3, "payment_component_type": 16,
    },
    "installments": {"status": 16},
    "interest_rate_configurations": {"currency": 3, "rate_type": 16, "periodicity": 16, "calculation_method": 16},
    "loan_installments": {"status": 16},
    "loan_movements": {"currency": 3, "movement_type": 24},
    "loans": {"name": 120, "currency": 3, "status": 16},
    "recurring_payments": {"transaction_type": 8, "currency": 3, "frequency": 8},
    "transfers": {"source_currency": 3, "destination_currency": 3},
    "user_settings": {"reporting_currency": 3, "timezone": 64},
    "users": {"display_name": 120},
}


def upgrade():
    for table, columns in OLD_LENGTHS.items():
        with op.batch_alter_table(table) as batch:
            for column, old_length in columns.items():
                batch.alter_column(column, existing_type=sa.String(old_length), type_=sa.String(125))


def downgrade():
    # PostgreSQL rejects a downgrade if stored values exceed the original length.
    for table, columns in OLD_LENGTHS.items():
        with op.batch_alter_table(table) as batch:
            for column, old_length in columns.items():
                batch.alter_column(column, existing_type=sa.String(125), type_=sa.String(old_length))
