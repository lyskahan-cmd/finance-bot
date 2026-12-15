"""Start command and language selection handlers."""
from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.orm import Session, sessionmaker
from bot.keyboards.common import language_keyboard
from bot.services import onboarding
from bot.services.i18n import text
from .onboarding import begin_or_resume_onboarding


def create_start_router() -> Router:
    router = Router(name="start")

    @router.message(CommandStart())
    async def start_command(message: Message, state: FSMContext, session_factory: sessionmaker[Session]) -> None:
        await state.clear()
        with session_factory() as session:
            user = onboarding.repositories.get_user_by_telegram_id(session, message.from_user.id)
            language = None if user is None else onboarding.get_or_create_existing_user_settings(session, message.from_user.id)[1]
            user_id = None if user is None else user.id
        if language is None:
            await message.answer(text("en", "onboarding.language_prompt"), reply_markup=language_keyboard())
            return
        await begin_or_resume_onboarding(message, state, session_factory, user_id, language)

    @router.callback_query(F.data.startswith("language:"))
    async def choose_language(callback: CallbackQuery, state: FSMContext, session_factory: sessionmaker[Session]) -> None:
        language = (callback.data or "").partition(":")[2]
        if language not in {"ru", "en"}:
            await callback.answer()
            return
        with session_factory() as session:
            user, saved_language = onboarding.register_user(session, callback.from_user.id, language)
        await callback.answer()
        if callback.message:
            await begin_or_resume_onboarding(callback.message, state, session_factory, user.id, saved_language)

    return router
