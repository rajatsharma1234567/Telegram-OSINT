# Authorized Telegram Keyword Monitor

A single-host Python service for keyword alerts from Telegram groups the operator is authorized to monitor. It is designed for approved groups and operator review, not private chats, covert monitoring, user profiling, or collection of sensitive personal information.

## Project Layout

- [`bots/`](./bots/) contains the controller, observer, and analyzer Telegram bots.
- [`core/`](./core/) contains validated configuration, keyword matching, SQLite persistence, and the async runner.
- [`operations/`](./operations/) contains runtime health checks.
- [`tests/`](./tests/) contains unit tests for configuration, matching, and storage.
- [`deploy/`](./deploy/) contains the Docker Compose deployment definition.
- [`.github/workflows/`](./.github/workflows/) runs tests on pushes and pull requests.

The controller lets allowlisted operators create, pause, resume, and delete rules for approved numeric group IDs. The observer sends minimal match alerts without message or account details. The analyzer provides aggregate reports and database status. All bots share one SQLite database.

## Setup

Use Python 3.10 or newer and create three separate bot tokens with [@BotFather](https://t.me/BotFather). Install dependencies with `python -m pip install -r requirements.txt`, then run `python -m core.runner`. Configure the values in [`.env.example`](./.env.example) in the process environment or secret manager; the application does not load `.env` files automatically.

Required settings are `CONTROLLER_BOT_TOKEN`, `OBSERVER_BOT_TOKEN`, `ANALYZER_BOT_TOKEN`, `ALERT_CHAT_ID`, `OPERATOR_IDS`, and `ALLOWED_CHAT_IDS`. Only numeric group IDs explicitly included in the allowlist can be monitored. Controller commands include `/newtask`, `/tasks`, `/pause <id>`, `/resume <id>`, and `/deletetask <id>`. Analyzer commands include `/status` and `/report`.

Run tests with `python -m unittest discover -s tests -v`. For Docker, copy `.env.example` to `.env`, set real values, then run `docker compose --file deploy/compose.yml up --build --detach`. The container uses a non-root account, read-only root filesystem, and persistent SQLite volume.

## Readiness and Privacy

The application has focused unit tests and a pinned dependency, but it is not certified or deployment-ready. SQLite is for a single host. Secret management, encrypted backups, monitoring, deployment automation, legal review, participant notice, access reviews, backup/restore drills, and incident response remain the deploying organization's responsibility. Validate bot visibility, permissions, alert delivery, connectivity recovery, shutdown, and database failure behavior in a non-production environment first.

Never commit real credentials, Telegram sessions, databases, logs, or collected data. `.gitignore` does not remove files already tracked. Review staged files before publishing. Replace the copyright-holder placeholder in [`LICENSE`](./LICENSE) before release.
