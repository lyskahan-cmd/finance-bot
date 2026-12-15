"""Main menu responses; feature work is intentionally reserved for later stages."""
from aiogram import F, Router
from aiogram.types import Message
from sqlalchemy.orm import Session, sessionmaker
from database.repositories import get_user_by_telegram_id, get_user_settings
from bot.services.i18n import text

MENU_KEYS = ("add_expense", "savings", "previous_month", "comparison", "converter", "settings")


def menu_labels(language: str) -> set[str]:
    return {text(language, f"menu.{key}") for key in MENU_KEYS}


def create_menu_router() -> Router:
    router = Router(name="menu")

    @router.message(F.text)
    async def menu_placeholder(message: Message, session_factory: sessionmaker[Session]) -> None:
        with session_factory() as session:
            user = get_user_by_telegram_id(session, message.from_user.id)
            if user is None:
                return
            settings = get_user_settings(session, user.id)
            if settings is None:
                return
            language = settings.language
        if message.text in menu_labels(language):
            await message.answer(text(language, "menu.feature_later"))

    return router
