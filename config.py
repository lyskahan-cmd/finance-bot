"""Application configuration loaded from environment variables."""
import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")


def get_database_url() -> str:
    """Return the configured database URL, defaulting to this project's DB file."""
    return os.getenv("DATABASE_URL", f"sqlite:///{PROJECT_ROOT / 'finance_bot.db'}")


def get_telegram_bot_token() -> str:
    """Read the Telegram token from the local environment, never source code."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing. Add your BotFather token to the project's .env file.")
    return token


DATABASE_URL = get_database_url()
