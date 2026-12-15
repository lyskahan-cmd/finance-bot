from datetime import datetime, timezone
from decimal import Decimal

import pytest
from aiogram import Bot
from aiogram.methods import AnswerCallbackQuery, SendMessage
from aiogram.types import CallbackQuery, Chat, Message, Update, User as TelegramUser
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from bot.handlers import build_dispatcher
from bot.services.i18n import text
from config import get_telegram_bot_token
from database.models import Base, ExchangeRate, User, UserSettings
from database.repositories import save_exchange_rate
from main import create_bot, run_polling


@pytest.fixture
def telegram_db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    try:
        yield factory
    finally:
        engine.dispose()


@pytest.fixture
def telegram_api(monkeypatch):
    calls = []

    async def fake_call(self, method, request_timeout=None):
        calls.append(method)
        if isinstance(method, AnswerCallbackQuery):
            return True
        if isinstance(method, SendMessage):
            return True
        return True

    monkeypatch.setattr(Bot, "__call__", fake_call)
    return calls


def telegram_user(user_id=7123):
    return TelegramUser(id=user_id, is_bot=False, first_name="Test")


def message_update(update_id, user_id, message_id, message_text):
    message = Message(
        message_id=message_id,
        date=datetime.now(timezone.utc),
        chat=Chat(id=user_id, type="private"),
        from_user=telegram_user(user_id),
        text=message_text,
    )
    return Update(update_id=update_id, message=message)


def language_update(update_id, user_id, language):
    callback = CallbackQuery(
        id=f"callback-{update_id}",
        from_user=telegram_user(user_id),
        chat_instance="test-chat",
        data=f"language:{language}",
        message=Message(
            message_id=update_id,
            date=datetime.now(timezone.utc),
            chat=Chat(id=user_id, type="private"),
            from_user=telegram_user(user_id),
            text=text("en", "onboarding.language_prompt"),
        ),
    )
    return Update(update_id=update_id, callback_query=callback)


async def feed(dispatcher, bot, factory, update):
    await dispatcher.feed_update(bot, update, session_factory=factory)


@pytest.mark.asyncio
async def test_new_user_selects_and_persists_language_then_sets_all_rates(telegram_db, telegram_api):
    factory = telegram_db
    dispatcher = build_dispatcher()
    bot = Bot(token="123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi")

    await feed(dispatcher, bot, factory, message_update(1, 7123, 1, "/start"))
    first_send = next(method for method in telegram_api if isinstance(method, SendMessage))
    assert first_send.text == text("en", "onboarding.language_prompt")
    with factory() as session:
        assert session.scalar(select(User).where(User.telegram_id == 7123)) is None

    await feed(dispatcher, bot, factory, language_update(2, 7123, "en"))
    with factory() as session:
        user = session.scalar(select(User).where(User.telegram_id == 7123))
        settings = session.scalar(select(UserSettings).where(UserSettings.user_id == user.id))
        assert settings.language == "en"
    sends = [method for method in telegram_api if isinstance(method, SendMessage)]
    assert sends[-1].text == "Enter the rate: 1 RON = ? BYN"

    await feed(dispatcher, bot, factory, message_update(3, 7123, 2, "not a number"))
    await feed(dispatcher, bot, factory, message_update(4, 7123, 3, "0"))
    with factory() as session:
        assert session.scalars(select(ExchangeRate)).all() == []
    sends = [method for method in telegram_api if isinstance(method, SendMessage)]
    assert sends[-1].text == text("en", "onboarding.rate_invalid")

    for update_id, value, currency in [
        (5, "0.12", "BYN"), (6, "0.045", "EUR"), (7, "0.23", "USD"), (8, "0.31", "RUB"),
    ]:
        await feed(dispatcher, bot, factory, message_update(update_id, 7123, update_id, value))
        if currency != "RUB":
            next_currency = {"BYN": "EUR", "EUR": "USD", "USD": "RUB"}[currency]
            sends = [method for method in telegram_api if isinstance(method, SendMessage)]
            assert sends[-1].text == f"Enter the rate: 1 RON = ? {next_currency}"

    with factory() as session:
        rates = {rate.to_currency: rate.rate for rate in session.scalars(select(ExchangeRate)).all()}
        settings = session.scalar(select(UserSettings))
    assert settings.language == "en"
    assert rates == {
        "BYN": Decimal("0.120000000000"),
        "EUR": Decimal("0.045000000000"),
        "USD": Decimal("0.230000000000"),
        "RUB": Decimal("0.310000000000"),
    }
    sends = [method for method in telegram_api if isinstance(method, SendMessage)]
    assert sends[-1].text == text("en", "onboarding.complete")
    await bot.session.close()


@pytest.mark.asyncio
async def test_interrupted_onboarding_resumes_at_first_missing_rate(telegram_db, telegram_api):
    factory = telegram_db
    with factory.begin() as session:
        user = User(telegram_id=8222)
        session.add(user)
        session.flush()
        session.add(UserSettings(user_id=user.id, language="ru", preferred_currency="RON"))
        save_exchange_rate(session, user.id, "BYN", Decimal("0.12"))

    # A new dispatcher simulates a process restart and lost in-memory FSM state.
    dispatcher = build_dispatcher()
    bot = Bot(token="123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi")
    await feed(dispatcher, bot, factory, message_update(10, 8222, 10, "/start"))
    sends = [method for method in telegram_api if isinstance(method, SendMessage)]
    assert sends[-1].text == "Введите курс: 1 RON = ? EUR"
    await bot.session.close()


@pytest.mark.asyncio
async def test_existing_user_keeps_saved_language_and_is_not_asked_to_choose(telegram_db, telegram_api):
    factory = telegram_db
    with factory.begin() as session:
        user = User(telegram_id=9333)
        session.add(user)
        session.flush()
        session.add(UserSettings(user_id=user.id, language="en", preferred_currency="RON"))
        for currency in ("BYN", "EUR", "USD", "RUB"):
            save_exchange_rate(session, user.id, currency, Decimal("0.1"))

    dispatcher = build_dispatcher()
    bot = Bot(token="123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi")
    await feed(dispatcher, bot, factory, message_update(20, 9333, 20, "/start"))
    sends = [method for method in telegram_api if isinstance(method, SendMessage)]
    assert sends[-1].text == text("en", "onboarding.complete")
    assert sends[-1].reply_markup.keyboard[0][0].text == text("en", "menu.add_expense")
    assert not any(isinstance(method, SendMessage) and method.reply_markup and getattr(method.reply_markup, "inline_keyboard", None) for method in telegram_api)
    await bot.session.close()


def test_bot_startup_uses_environment_token(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi")
    assert get_telegram_bot_token().startswith("123456:")
    bot = create_bot()
    assert bot.token == "123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi"


def test_missing_token_is_rejected(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="TELEGRAM_BOT_TOKEN"):
        get_telegram_bot_token()


@pytest.mark.asyncio
async def test_polling_startup_uses_dispatcher(monkeypatch):
    bot = Bot(token="123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi")
    observed = {}

    async def fake_start_polling(dispatcher, passed_bot, **kwargs):
        observed["bot"] = passed_bot
        observed["factory"] = kwargs["session_factory"]

    from aiogram import Dispatcher
    monkeypatch.setattr(Dispatcher, "start_polling", fake_start_polling)
    marker_factory = object()
    await run_polling(bot, marker_factory)
    assert observed == {"bot": bot, "factory": marker_factory}
    await bot.session.close()
