from datetime import date
from decimal import Decimal
import pytest
from sqlalchemy.exc import IntegrityError
from database import repositories as repo
from database.models import Expense, SavingsTransaction


def user(session, telegram_id=101):
    result = repo.create_user(session, telegram_id)
    session.commit()
    return result


def test_user_creation_and_duplicate_prevention(session):
    first = user(session)
    assert repo.get_user_by_telegram_id(session, 101).id == first.id
    with pytest.raises(IntegrityError):
        repo.create_user(session, 101)
    session.rollback()


def test_settings_create_and_retrieve(session):
    person = user(session)
    settings = repo.create_user_settings(session, person.id)
    session.commit()
    assert repo.get_user_settings(session, person.id).language == "ru"
    assert settings.preferred_currency == "RON"


def test_expenses_monthly_category_and_user_isolation(session):
    a, b = user(session, 101), user(session, 202)
    repo.add_expense(session, a.id, 1250, "food", date(2026, 12, 1))
    repo.add_expense(session, a.id, 500, "games", date(2026, 12, 31))
    repo.add_expense(session, a.id, 900, "food", date(2027, 1, 1))
    repo.add_expense(session, b.id, 400, "food", date(2026, 12, 3))
    session.commit()
    assert repo.calculate_monthly_expenses(session, a.id, 2026, 12) == 1750
    assert [e.amount_minor for e in repo.get_expenses(session, a.id, category_code="food")] == [1250, 900]
    assert all(e.user_id == a.id for e in repo.get_expenses(session, a.id))
    with pytest.raises(ValueError):
        repo.add_expense(session, a.id, 0, "food", date.today())


def test_savings_deposits_withdrawals_balance_and_separate_records(session):
    person = user(session)
    repo.add_savings_transaction(session, person.id, 10_000, "deposit", date(2026, 12, 1))
    repo.add_savings_transaction(session, person.id, 2500, "withdrawal", date(2026, 12, 4))
    repo.add_expense(session, person.id, 700, "food", date(2026, 12, 5))
    session.commit()
    assert repo.calculate_savings_balance(session, person.id) == 7500
    assert session.query(SavingsTransaction).count() == 2
    assert session.query(Expense).count() == 1


def test_exchange_rates_are_decimal_updatable_and_per_user(session):
    a, b = user(session, 101), user(session, 202)
    first = repo.save_exchange_rate(session, a.id, "EUR", "0.234567890123")
    first_id = first.id
    session.commit()
    updated = repo.save_exchange_rate(session, a.id, "EUR", Decimal("0.25"))
    repo.save_exchange_rate(session, b.id, "EUR", "0.3")
    session.commit()
    assert updated.id == first_id
    assert repo.get_exchange_rate(session, a.id, "EUR").rate == Decimal("0.250000000000")
    assert repo.get_exchange_rate(session, b.id, "EUR").rate == Decimal("0.300000000000")
    with pytest.raises(ValueError):
        repo.save_exchange_rate(session, a.id, "EUR", "nan")


def test_delete_expenses_does_not_delete_savings(session):
    a, b = user(session, 101), user(session, 202)
    repo.add_expense(session, a.id, 100, "food", date.today())
    repo.add_expense(session, b.id, 200, "food", date.today())
    repo.add_savings_transaction(session, a.id, 500, "deposit", date.today())
    session.commit()
    assert repo.delete_expense_history(session, a.id) == 1
    session.commit()
    assert repo.get_expenses(session, a.id) == []
    assert len(repo.get_expenses(session, b.id)) == 1
    assert repo.calculate_savings_balance(session, a.id) == 500


def test_engine_initializes_tables(session):
    assert repo.create_user(session, 333).telegram_id == 333
    session.rollback()
