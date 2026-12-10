"""SQLAlchemy 2.0 data models for the finance bot."""
from __future__ import annotations
from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    settings: Mapped["UserSettings"] = relationship(back_populates="user", cascade="all, delete-orphan", passive_deletes=True, uselist=False)
    expenses: Mapped[list["Expense"]] = relationship(back_populates="user", passive_deletes=True)
    savings_transactions: Mapped[list["SavingsTransaction"]] = relationship(back_populates="user", passive_deletes=True)
    exchange_rates: Mapped[list["ExchangeRate"]] = relationship(back_populates="user", passive_deletes=True)


class UserSettings(Base):
    __tablename__ = "user_settings"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(2), default="ru", nullable=False)
    preferred_currency: Mapped[str] = mapped_column(String(3), default="RON", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    user: Mapped[User] = relationship(back_populates="settings")
    __table_args__ = (CheckConstraint("language IN ('ru', 'en')", name="ck_settings_language"), CheckConstraint("preferred_currency = 'RON'", name="ck_settings_currency"))


class Expense(Base):
    __tablename__ = "expenses"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    amount_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="RON", nullable=False)
    category_code: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    user: Mapped[User] = relationship(back_populates="expenses")
    __table_args__ = (CheckConstraint("amount_minor > 0", name="ck_expense_amount_positive"), CheckConstraint("currency = 'RON'", name="ck_expense_currency"), Index("ix_expenses_user_date", "user_id", "expense_date"))


class SavingsTransaction(Base):
    __tablename__ = "savings_transactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    amount_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(10), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True)
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    user: Mapped[User] = relationship(back_populates="savings_transactions")
    __table_args__ = (CheckConstraint("amount_minor > 0", name="ck_savings_amount_positive"), CheckConstraint("transaction_type IN ('deposit', 'withdrawal')", name="ck_savings_type"), Index("ix_savings_user_date", "user_id", "transaction_date"))


class ExchangeRate(Base):
    __tablename__ = "exchange_rates"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    from_currency: Mapped[str] = mapped_column(String(3), default="RON", nullable=False)
    to_currency: Mapped[str] = mapped_column(String(3), nullable=False)
    # Numeric is persisted by SQLAlchemy as a decimal value (never a Python float).
    rate: Mapped[Decimal] = mapped_column(Numeric(24, 12, asdecimal=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    user: Mapped[User] = relationship(back_populates="exchange_rates")
    __table_args__ = (UniqueConstraint("user_id", "from_currency", "to_currency", name="uq_exchange_rate_user_pair"), CheckConstraint("from_currency = 'RON'", name="ck_rate_from_currency"), CheckConstraint("to_currency IN ('BYN', 'EUR', 'USD', 'RUB')", name="ck_rate_to_currency"), CheckConstraint("rate > 0", name="ck_rate_positive"))
