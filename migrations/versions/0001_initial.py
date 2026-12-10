"""Create the initial finance tables.

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("telegram_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("telegram_id", name="uq_users_telegram_id"))
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"], unique=False)
    op.create_table("user_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(length=2), nullable=False),
        sa.Column("preferred_currency", sa.String(length=3), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("language IN ('ru', 'en')", name="ck_settings_language"),
        sa.CheckConstraint("preferred_currency = 'RON'", name="ck_settings_currency"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", name="uq_user_settings_user_id"))
    op.create_index("ix_user_settings_user_id", "user_settings", ["user_id"])
    op.create_table("expenses",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("amount_minor", sa.Integer(), nullable=False), sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("category_code", sa.String(length=40), nullable=False), sa.Column("description", sa.String(length=500)),
        sa.Column("expense_date", sa.Date(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount_minor > 0", name="ck_expense_amount_positive"),
        sa.CheckConstraint("currency = 'RON'", name="ck_expense_currency"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"))
    op.create_index("ix_expenses_user_id", "expenses", ["user_id"])
    op.create_index("ix_expenses_expense_date", "expenses", ["expense_date"])
    op.create_index("ix_expenses_user_date", "expenses", ["user_id", "expense_date"])
    op.create_table("savings_transactions",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("amount_minor", sa.Integer(), nullable=False), sa.Column("transaction_type", sa.String(length=10), nullable=False),
        sa.Column("description", sa.String(length=500)), sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount_minor > 0", name="ck_savings_amount_positive"),
        sa.CheckConstraint("transaction_type IN ('deposit', 'withdrawal')", name="ck_savings_type"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"))
    op.create_index("ix_savings_transactions_user_id", "savings_transactions", ["user_id"])
    op.create_index("ix_savings_transactions_transaction_date", "savings_transactions", ["transaction_date"])
    op.create_index("ix_savings_user_date", "savings_transactions", ["user_id", "transaction_date"])
    op.create_table("exchange_rates",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("from_currency", sa.String(length=3), nullable=False), sa.Column("to_currency", sa.String(length=3), nullable=False),
        sa.Column("rate", sa.Numeric(precision=24, scale=12), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("from_currency = 'RON'", name="ck_rate_from_currency"),
        sa.CheckConstraint("to_currency IN ('BYN', 'EUR', 'USD', 'RUB')", name="ck_rate_to_currency"),
        sa.CheckConstraint("rate > 0", name="ck_rate_positive"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("user_id", "from_currency", "to_currency", name="uq_exchange_rate_user_pair"))
    op.create_index("ix_exchange_rates_user_id", "exchange_rates", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_exchange_rates_user_id", table_name="exchange_rates")
    op.drop_table("exchange_rates")
    op.drop_index("ix_savings_user_date", table_name="savings_transactions")
    op.drop_index("ix_savings_transactions_transaction_date", table_name="savings_transactions")
    op.drop_index("ix_savings_transactions_user_id", table_name="savings_transactions")
    op.drop_table("savings_transactions")
    op.drop_index("ix_expenses_user_date", table_name="expenses")
    op.drop_index("ix_expenses_expense_date", table_name="expenses")
    op.drop_index("ix_expenses_user_id", table_name="expenses")
    op.drop_table("expenses")
    op.drop_index("ix_user_settings_user_id", table_name="user_settings")
    op.drop_table("user_settings")
    op.drop_index("ix_users_telegram_id", table_name="users")
    op.drop_table("users")
