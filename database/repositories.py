"""Reusable database operations. Callers own the session and transaction boundary."""
from __future__ import annotations
from datetime import date
from decimal import Decimal
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from .models import Expense, ExchangeRate, SavingsTransaction, User, UserSettings

CATEGORIES = frozenset({"food", "games", "online_shopping", "transport", "clothing", "entertainment", "home", "subscriptions", "education", "other"})
RATE_CURRENCIES = frozenset({"BYN", "EUR", "USD", "RUB"})


def create_user(session: Session, telegram_id: int) -> User:
    user = User(telegram_id=telegram_id)
    session.add(user)
    session.flush()  # Unique constraint reports duplicate IDs at this call.
    return user


def get_user_by_telegram_id(session: Session, telegram_id: int) -> User | None:
    return session.scalar(select(User).where(User.telegram_id == telegram_id))


def get_user(session: Session, user_id: int) -> User | None:
    return session.get(User, user_id)


def create_user_settings(session: Session, user_id: int, language: str = "ru", preferred_currency: str = "RON") -> UserSettings:
    if language not in {"ru", "en"}:
        raise ValueError("language must be 'ru' or 'en'")
    if preferred_currency != "RON":
        raise ValueError("preferred_currency must be 'RON'")
    settings = UserSettings(user_id=user_id, language=language, preferred_currency=preferred_currency)
    session.add(settings)
    session.flush()
    return settings


def get_user_settings(session: Session, user_id: int) -> UserSettings | None:
    return session.scalar(select(UserSettings).where(UserSettings.user_id == user_id))


def add_expense(session: Session, user_id: int, amount_minor: int, category_code: str, expense_date: date, description: str | None = None) -> Expense:
    if isinstance(amount_minor, bool) or not isinstance(amount_minor, int) or amount_minor <= 0:
        raise ValueError("amount_minor must be a positive integer number of bani")
    if category_code not in CATEGORIES:
        raise ValueError("Unknown category code")
    expense = Expense(user_id=user_id, amount_minor=amount_minor, currency="RON", category_code=category_code, expense_date=expense_date, description=description)
    session.add(expense)
    session.flush()
    return expense


def get_expenses(session: Session, user_id: int, start_date: date | None = None, end_date: date | None = None, category_code: str | None = None) -> list[Expense]:
    query = select(Expense).where(Expense.user_id == user_id)
    if start_date is not None:
        query = query.where(Expense.expense_date >= start_date)
    if end_date is not None:
        query = query.where(Expense.expense_date <= end_date)
    if category_code is not None:
        query = query.where(Expense.category_code == category_code)
    return list(session.scalars(query.order_by(Expense.expense_date, Expense.id)))


def calculate_monthly_expenses(session: Session, user_id: int, year: int, month: int) -> int:
    if month < 1 or month > 12:
        raise ValueError("month must be between 1 and 12")
    start = date(year, month, 1)
    end = date(year + (month == 12), month % 12 + 1, 1)
    return session.scalar(select(func.coalesce(func.sum(Expense.amount_minor), 0)).where(Expense.user_id == user_id, Expense.expense_date >= start, Expense.expense_date < end)) or 0


def add_savings_transaction(session: Session, user_id: int, amount_minor: int, transaction_type: str, transaction_date: date, description: str | None = None) -> SavingsTransaction:
    if isinstance(amount_minor, bool) or not isinstance(amount_minor, int) or amount_minor <= 0:
        raise ValueError("amount_minor must be a positive integer number of bani")
    if transaction_type not in {"deposit", "withdrawal"}:
        raise ValueError("transaction_type must be 'deposit' or 'withdrawal'")
    transaction = SavingsTransaction(user_id=user_id, amount_minor=amount_minor, transaction_type=transaction_type, transaction_date=transaction_date, description=description)
    session.add(transaction)
    session.flush()
    return transaction


def calculate_savings_balance(session: Session, user_id: int) -> int:
    deposits = session.scalar(select(func.coalesce(func.sum(SavingsTransaction.amount_minor), 0)).where(SavingsTransaction.user_id == user_id, SavingsTransaction.transaction_type == "deposit")) or 0
    withdrawals = session.scalar(select(func.coalesce(func.sum(SavingsTransaction.amount_minor), 0)).where(SavingsTransaction.user_id == user_id, SavingsTransaction.transaction_type == "withdrawal")) or 0
    return deposits - withdrawals


def save_exchange_rate(session: Session, user_id: int, to_currency: str, rate: Decimal | str) -> ExchangeRate:
    if to_currency not in RATE_CURRENCIES:
        raise ValueError("Unsupported target currency")
    try:
        decimal_rate = rate if isinstance(rate, Decimal) else Decimal(rate)
    except (ValueError, TypeError):
        raise ValueError("rate must be a positive decimal value") from None
    if not decimal_rate.is_finite() or decimal_rate <= 0:
        raise ValueError("rate must be a positive decimal value")
    existing = session.scalar(select(ExchangeRate).where(ExchangeRate.user_id == user_id, ExchangeRate.from_currency == "RON", ExchangeRate.to_currency == to_currency))
    if existing is None:
        existing = ExchangeRate(user_id=user_id, from_currency="RON", to_currency=to_currency, rate=decimal_rate)
        session.add(existing)
    else:
        existing.rate = decimal_rate
    session.flush()
    return existing


def get_exchange_rate(session: Session, user_id: int, to_currency: str) -> ExchangeRate | None:
    return session.scalar(select(ExchangeRate).where(ExchangeRate.user_id == user_id, ExchangeRate.from_currency == "RON", ExchangeRate.to_currency == to_currency))


def delete_expense_history(session: Session, user_id: int) -> int:
    """Delete only this user's expenses and return the number of deleted rows."""
    result = session.execute(delete(Expense).where(Expense.user_id == user_id))
    return result.rowcount or 0
