"""Resumable, database-backed exchange-rate onboarding conversation."""
from decimal import Decimal
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardRemove
from sqlalchemy.orm import Session, sessionmaker
from bot.keyboards.common import main_menu_keyboard, onboarding_keyboard
from bot.services.i18n import text
from bot.services.onboarding import get_missing_rate_currencies, parse_positive_rate, RATE_CURRENCIES
from database.repositories import get_user_by_telegram_id, save_exchange_rate


class OnboardingStates(StatesGroup):
    exchange_rate = State()


async def begin_or_resume_onboarding(message: Message, state: FSMContext, session_factory: sessionmaker[Session], user_id: int, language: str) -> None:
    with session_factory() as session:
        missing = get_missing_rate_currencies(session, user_id)
    if not missing:
        await state.clear()
        await message.answer(text(language, "onboarding.complete"), reply_markup=main_menu_keyboard(language))
        return
    await _ask_for_rate(message, state, language, missing[0])


async def _ask_for_rate(message: Message, state: FSMContext, language: str, currency: str) -> None:
    await state.set_state(OnboardingStates.exchange_rate)
    await state.update_data(currency=currency, language=language)
    await message.answer(text(language, "onboarding.rate_prompt", currency=currency), reply_markup=onboarding_keyboard(language))


def create_onboarding_router() -> Router:
    router = Router(name="onboarding")

    @router.message(OnboardingStates.exchange_rate, F.text)
    async def receive_exchange_rate(message: Message, state: FSMContext, session_factory: sessionmaker[Session]) -> None:
        data = await state.get_data()
        language = data["language"]
        current_currency = data["currency"]
        back_label = text(language, "onboarding.back")
        cancel_label = text(language, "onboarding.cancel")

        if message.text == cancel_label:
            await state.clear()
            await message.answer(text(language, "onboarding.paused"), reply_markup=ReplyKeyboardRemove())
            return

        if message.text == back_label:
            current_index = RATE_CURRENCIES.index(current_currency)
            previous_currency = RATE_CURRENCIES[max(0, current_index - 1)]
            await _ask_for_rate(message, state, language, previous_currency)
            return

        rate: Decimal | None = parse_positive_rate(message.text or "")
        if rate is None:
            await message.answer(text(language, "onboarding.rate_invalid"), reply_markup=onboarding_keyboard(language))
            return

        with session_factory() as session:
            user = get_user_by_telegram_id(session, message.from_user.id)
            if user is None:
                await state.clear()
                await message.answer(text(language, "onboarding.paused"), reply_markup=ReplyKeyboardRemove())
                return
            save_exchange_rate(session, user.id, current_currency, rate)
            session.commit()
            missing = get_missing_rate_currencies(session, user.id)

        await message.answer(text(language, "onboarding.rate_saved"))
        if missing:
            await _ask_for_rate(message, state, language, missing[0])
        else:
            await state.clear()
            await message.answer(text(language, "onboarding.complete"), reply_markup=main_menu_keyboard(language))

    return router
