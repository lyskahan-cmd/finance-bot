# Personal Finance Telegram Bot — Stages 1 and 2

This project contains the SQLite database foundation and Telegram language/rate onboarding. It uses Python 3.12+, aiogram 3, SQLAlchemy, Alembic, and pytest. Expense entry and the other menu features are reserved for later stages.

## 1. Install and prepare the project

Open Terminal and go to the project folder:

```bash
cd /Users/maxim/Documents/finance_bot
```

Create and activate a private Python environment, then install the project libraries:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

This keeps the project libraries separate from system Python.

## 2. Create a Telegram bot token

1. Open Telegram and search for **@BotFather** (the official bot-management account).
2. Send `/newbot` and follow its prompts to choose a display name and a username ending in `bot`.
3. BotFather will provide a secret token. Keep it private.
4. Copy the example environment file and open `.env` in a text editor:

   ```bash
   cp .env.example .env
   ```

5. Set the token on the `TELEGRAM_BOT_TOKEN` line in `.env`:

   ```text
   TELEGRAM_BOT_TOKEN=paste_your_token_here
   ```

   Do not include quote marks. The `.env` file is ignored by Git; never send or publish it. The example file contains no real token.

## 3. Initialize the database

The bot applies pending Alembic migrations when it starts. To create or update the database separately, run:

```bash
alembic upgrade head
```

The default database file is `finance_bot.db` in the project folder. You can optionally set another `DATABASE_URL` in `.env`.

## 4. Start the Telegram bot

With `.venv` active and the token saved in `.env`, run:

```bash
python main.py
```

Open your bot in Telegram and send `/start`. A new user sees the language buttons. After choosing a language, enter the four rates one at a time. Rates are never downloaded from the internet. If setup is interrupted, send `/start` again and the bot asks for the first rate still missing. Returning users keep their saved language and are not asked to choose again.

When onboarding finishes, the bot shows the localized main menu. Menu actions are placeholders at this stage; expense management is not implemented yet.

## 5. Try both languages and run automated tests

To see language selection manually, start a chat with your bot and send `/start`, then select **Русский** or **English**. For a second-language check, use a second Telegram account or reset only a test database. Automated tests exercise both languages with mocked Telegram updates and do not need a real Telegram account or token.

Run all tests with:

```bash
python -m pytest
```

The tests use temporary databases and do not alter your personal `finance_bot.db`.

## Data design

- RON is recorded as integer bani. Rates are parsed and stored as `Decimal` values.
- The selected language and each exchange rate are saved per user.
- Each rate is stored as the user enters it. This database-backed progress lets `/start` resume setup after a bot restart.
- Display translations come from `locales/ru.json` and `locales/en.json`; category codes remain stable database identifiers.
