"""Stage 1 entry point: initialize the database through Alembic migrations."""
from alembic import command
from alembic.config import Config
from config import DATABASE_URL, PROJECT_ROOT


def main() -> None:
    """Apply pending migrations without bypassing the migration history."""
    alembic_config = Config(str(PROJECT_ROOT / "alembic.ini"))
    alembic_config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))
    command.upgrade(alembic_config, "head")
    print("Database is ready. Telegram bot functionality will be added in a later stage.")


if __name__ == "__main__":
    main()
