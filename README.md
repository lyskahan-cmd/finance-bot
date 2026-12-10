# Personal Finance Telegram Bot — Stage 1

This stage creates the project's database foundation. It does **not** connect to Telegram yet. It uses Python, SQLite, SQLAlchemy, Alembic migrations, and pytest.

## Requirements

Install Python 3.12 or newer. Check with:

```bash
python3 --version
```

The machine used to prepare this workspace has Python 3.9.6, below the requested version. The code uses modern Python type syntax and the project targets Python 3.12+. Please install Python 3.12+ (for example with the official Python installer) before running it. No system Python packages were installed.

## Setup

Open a terminal in the project folder and run:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

The virtual environment keeps project libraries separate from your system Python. The default database is `finance_bot.db` in this folder. `.env` is ignored by Git; `.env.example` contains only a safe local default.

## Create or update the database

```bash
alembic upgrade head
```

This applies the checked-in initial migration and creates the tables. When the schema changes in a future stage, create a migration with `alembic revision --autogenerate -m "describe change"`, inspect the generated file, then apply it with `alembic upgrade head`.

## Run the project

```bash
python main.py
```

This checks that the database is ready. Telegram polling and bot commands are intentionally for a later stage.

## Run tests

```bash
pytest
```

The tests use a fresh in-memory SQLite database, so they do not touch your local `finance_bot.db`.

## Data design

- RON is recorded as integer bani (for example, 12.50 RON is `1250`). Use `Decimal` to convert bani for display: `Decimal(amount_minor) / Decimal(100)`.
- Savings deposits and withdrawals are separate rows from expenses. Savings balance is deposits minus withdrawals.
- Rates are stored and returned as `Decimal`; pass decimal strings such as `"0.2345"`, never floats. Updating a rate changes only the current rate row, not past financial transactions.
- Categories use stable codes such as `online_shopping`. Russian and English display labels live in `locales/`.
- Foreign keys prevent deleting a user while they have expenses, savings, or rates. Deleting expense history removes only that user's expense rows.
