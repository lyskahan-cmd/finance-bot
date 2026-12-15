"""Database-backed onboarding decisions and exchange-rate validation."""
from decimal import Decimal, InvalidOperation
from sqlalchemy import select
from sqlalchemy.orm import Session
from database import repositories
from database.models import ExchangeRate, User

RATE_CURRENCIES = ("BYN", "EUR", "USD", "RUB")


def get_or_create_existing_user_settings(session: Session, telegram_id: int) -> tuple[User, str]:
    """Return a returning user's saved language; legacy settings default to Russian."""
    user = repositories.get_user_by_telegram_id(session, telegram_id)
    if user is None:
        raise LookupError("User has not selected a language")
    settings = repositories.get_user_settings(session, user.id)
    if settings is None:
        settings = repositories.create_user_settings(session, user.id, language="ru")
        session.commit()
    return user, settings.language


def register_user(session: Session, telegram_id: int, language: str) -> tuple[User, str]:
    """Create the selected user's records or reuse an earlier registration."""
    user = repositories.get_user_by_telegram_id(session, telegram_id)
    if user is None:
        user = repositories.create_user(session, telegram_id)
    settings = repositories.get_user_settings(session, user.id)
    if settings is None:
        settings = repositories.create_user_settings(session, user.id, language=language)
    session.commit()
    return user, settings.language


def get_missing_rate_currencies(session: Session, user_id: int) -> list[str]:
    configured = set(session.scalars(select(ExchangeRate.to_currency).where(ExchangeRate.user_id == user_id)))
    return [currency for currency in RATE_CURRENCIES if currency not in configured]


def parse_positive_rate(raw_value: str) -> Decimal | None:
    """Parse text as Decimal without converting through a binary float."""
    try:
        value = Decimal(raw_value.strip().replace(",", "."))
    except (InvalidOperation, ValueError):
        return None
    if not value.is_finite() or value <= 0:
        return None
    return value
