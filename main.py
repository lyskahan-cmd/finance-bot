"""Telegram bot entry point: migrate the database and start aiogram polling."""
import asyncio
from alembic import command
from alembic.config import Config
from aiogram import Bot
from sqlalchemy.engine import Engine
from config import DATABASE_URL, PROJECT_ROOT, get_telegram_bot_token
from database.connection import make_engine, make_session_factory
from bot.handlers import build_dispatcher


def initialize_database() -> Engine:
    """Apply pending Alembic migrations and return the shared database engine."""
    alembic_config = Config(str(PROJECT_ROOT / "alembic.ini"))
    alembic_config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))
    command.upgrade(alembic_config, "head")
    return make_engine(DATABASE_URL)


def create_bot(token: str | None = None) -> Bot:
    """Build the aiogram bot using the .env token unless a token is supplied."""
    return Bot(token=token or get_telegram_bot_token())


async def run_polling(bot: Bot, session_factory) -> None:
    dispatcher = build_dispatcher()
    await dispatcher.start_polling(bot, session_factory=session_factory)


async def main() -> None:
    # Check the secret before touching the database so a missing token is clear.
    token = get_telegram_bot_token()
    engine = initialize_database()
    bot = create_bot(token)
    try:
        await run_polling(bot, make_session_factory(engine))
    finally:
        await bot.session.close()
        engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
