"""Integration checks for fresh and pre-existing SQLite migration states."""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

from database.models import Base

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_upgrade(database_url: str) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(PROJECT_ROOT / "alembic.ini"), "upgrade", "head"],
        cwd=PROJECT_ROOT,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )


def test_fresh_database_is_created_by_alembic(tmp_path):
    database_path = tmp_path / "fresh.sqlite3"
    result = run_upgrade(f"sqlite:///{database_path}")
    assert result.returncode == 0, result.stderr

    with sqlite3.connect(database_path) as connection:
        names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"users", "user_settings", "expenses", "savings_transactions", "exchange_rates"} <= names
        assert connection.execute("SELECT version_num FROM alembic_version").fetchall() == [("0001_initial",)]


def test_existing_initialized_database_is_stamped_without_losing_data(tmp_path):
    database_path = tmp_path / "existing.sqlite3"
    engine = create_engine(f"sqlite:///{database_path}")
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO users (telegram_id, created_at) VALUES (456, '2026-01-01 00:00:00')"))
        # Simulate the empty version table left after an interrupted first migration.
        connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)"))
    engine.dispose()

    result = run_upgrade(f"sqlite:///{database_path}")
    assert result.returncode == 0, result.stderr

    with sqlite3.connect(database_path) as connection:
        assert connection.execute("SELECT telegram_id FROM users").fetchall() == [(456,)]
        assert connection.execute("SELECT version_num FROM alembic_version").fetchall() == [("0001_initial",)]
        assert connection.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1


def test_partial_unversioned_database_fails_without_modifying_it(tmp_path):
    database_path = tmp_path / "partial.sqlite3"
    with sqlite3.connect(database_path) as connection:
        connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, telegram_id INTEGER, created_at DATETIME)")

    result = run_upgrade(f"sqlite:///{database_path}")
    assert result.returncode != 0
    assert "partial finance database" in result.stderr.lower()
    with sqlite3.connect(database_path) as connection:
        names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert names == {"users"}
