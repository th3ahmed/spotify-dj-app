# Finance Monitor

A private, self-hosted, single-user personal finance tracking app. It ingests bank
transaction notifications (SMS forwarded from an iOS Shortcut, or email via IMAP polling),
parses them into structured transactions, categorizes spending, detects anomalies and
subscriptions, generates AI-powered advice via Claude, and sends push alerts via ntfy.sh.

## Tech stack

- Python + FastAPI (async), Uvicorn
- SQLAlchemy + SQLite + Alembic migrations
- APScheduler for background jobs
- Anthropic Claude for parsing, categorization, and advice
- Vanilla HTML/CSS/JS frontend (mobile-first)
- ntfy.sh for push notifications

## Setup

### 1. Configure environment

Copy `.env.example` to `.env` and fill in the values:

```bash
cp .env.example .env
```

- `SECRET_KEY`: a long random string used to sign session cookies. Generate with:
  ```bash
  python -c "import secrets; print(secrets.token_hex(32))"
  ```
- `INGEST_TOKEN`: a bearer token used to authenticate the `/api/ingest/sms` endpoint
  (used by the iOS Shortcut). Generate similarly.
- `DASHBOARD_USERNAME` / `DASHBOARD_PASSWORD_HASH`: credentials for the web dashboard
  (single user). Generate the password hash with:
  ```bash
  python -c "import bcrypt; print(bcrypt.hashpw(b'your-password', bcrypt.gensalt()).decode())"
  ```
- `ANTHROPIC_API_KEY`: your Anthropic API key, used for parsing, categorization, and advice.
- `NTFY_TOPIC`: a unique, hard-to-guess topic name for push notifications via ntfy.sh
  (see below).
- `IMAP_*`: optional. Leave blank to disable IMAP polling entirely - the scheduler job
  will skip gracefully.
- `DATABASE_URL`: defaults to a local SQLite file at `./data/finance.db`.

### 2. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 3. Run database migrations

```bash
alembic upgrade head
```

This creates `./data/finance.db` with all tables.

### 4. (Optional) Seed default categories and example rules

```bash
python scripts/seed_categories.py
```

This creates a default set of categories (Groceries, Dining, Transport, etc.) and a few
example categorization rules (e.g. "amazon" -> Shopping).

### 5. Run the app

Locally:

```bash
uvicorn app.main:app --reload
```

Or with Docker:

```bash
docker-compose up --build
```

The healthcheck endpoint is `/api/healthz` (no auth required).

### 6. Log in and onboard

Visit `http://localhost:8000/login`, log in with your dashboard credentials, then go to
`/onboarding` and paste a free-text description of your finances (accounts, recurring
expenses, debts, goals). Claude will parse this into a structured profile that you can
review, edit, and confirm. This profile is used as context for AI-generated advice.

## iOS Shortcut setup (SMS forwarding)

Because this app needs your bank SMS alerts, and iOS does not allow silent background
automations triggered by incoming messages, you'll set up a **Personal Automation** that
prompts you to forward the message with one tap.

1. Open the **Shortcuts** app on your iPhone.
2. Go to **Automation** -> **+** -> **Create Personal Automation**.
3. Choose **Message** as the trigger. Under "Sender", add your bank's SMS sender ID(s)
   (e.g. the short code or name your bank texts from).
4. **Important note on iOS limitations**: Apple requires that any automation triggered by
   "Message Received" show a confirmation banner before running - iOS will NOT run this
   silently in the background, even with "Notify When Run" turned off, for privacy/security
   reasons. You'll get a notification and need to tap it (or tap "Run" in the notification)
   for the automation to fire. This is a one-tap action, but it is not fully silent.
5. Add a **Get Contents of URL** action:
   - URL: `https://your-server/api/ingest/sms`
   - Method: `POST`
   - Headers: `Authorization: Bearer <INGEST_TOKEN>`, `Content-Type: application/json`
   - Request Body (JSON):
     ```json
     {
       "sender": "Shortcut Input's Sender",
       "body": "Shortcut Input's Content"
     }
     ```
     Use the Shortcuts "Message" variables for `Sender` and `Content` (the magic-variable
     picker in Shortcuts exposes these from the triggering message).
6. Turn off "Ask Before Running" if you're comfortable with that (you'll still get the
   one-tap confirmation banner due to the iOS restriction above).

Alternatively, set up **IMAP polling** (see `.env` `IMAP_*` settings) if your bank sends
transaction alerts via email - the scheduler polls every 10 minutes and requires no manual
interaction.

## Adding a new bank parser

Bank SMS/email formats vary widely. `app/parsing/banks/example_bank_a.py` and
`example_bank_b.py` are **templates** showing the expected structure - replace or extend
them once you have real sample messages from your bank(s):

1. Create a new file in `app/parsing/banks/`, e.g. `my_bank.py`.
2. Subclass `BankParser` (see `app/parsing/base.py`):
   - `key`: a short unique identifier for this parser.
   - `matches(sender, body)`: cheap check - does this message look like it's from this
     bank/format? Check the sender ID and/or a distinctive substring.
   - `parse(sender, body)`: extract a `ParsedTransaction` (amount, direction, currency,
     merchant, date, balance, account hint). Raise `ParseError` if the body doesn't match
     the expected format.
3. Register your parser in `app/parsing/registry.py` by adding it to the `PARSERS` list.
   Order matters - more specific parsers should come first.

If no registered parser matches (or all matching parsers raise `ParseError`), the
LLM-based fallback parser (`app/parsing/llm_fallback.py`) is used automatically, asking
Claude to extract the same fields. This works reasonably well but is slower and less
predictable than a dedicated regex parser, so it's worth writing a real parser once you
have a handful of sample messages for your bank.

You can inspect failed/low-confidence parses via `GET /api/ingest/raw-messages` and
manually resolve them via `POST /api/ingest/raw-messages/{id}/resolve`, or trigger a
reprocess via `POST /api/ingest/raw-messages/{id}/reprocess` after adding/fixing a parser.

## ntfy.sh setup

[ntfy.sh](https://ntfy.sh) is a free, simple push notification service.

1. Install the ntfy app on your phone (iOS App Store / Google Play), or use a web browser.
2. Pick a unique, hard-to-guess topic name (e.g. `finance-alerts-a8f3k2`) and set it as
   `NTFY_TOPIC` in your `.env`.
3. In the ntfy app, subscribe to that topic name (Settings -> Add subscription -> enter
   the topic name; if self-hosting ntfy, also set the server URL via `NTFY_BASE_URL`).
4. Test it from the dashboard: **Settings -> Send test alert**, or `POST /api/alerts/test`.

The app sends notifications for: large transactions, low balances, new subscriptions
detected, unusual spending, and budget warnings/overages.

## Background jobs

APScheduler runs the following jobs (configured in `app/scheduler/jobs.py`):

- `poll_imap` - every 10 minutes (skipped if `IMAP_HOST` is not set)
- `run_alert_checks` - every 30 minutes (re-checks account balances)
- `run_subscription_detection` - daily
- `run_anomaly_detection` - daily
- `run_budget_check` - daily
- `run_weekly_digest` - weekly (Mondays)

## Database backups

```bash
./scripts/backup_db.sh [destination_dir]
```

Uses SQLite's online `.backup` command, safe to run while the app is running. Defaults to
`./data/backups/`.
