# Telegram OSINT Monitoring Bot

A prototype for monitoring **authorized Telegram groups and channels** for user-configured keywords, then reporting matches to designated operators. The project is intended to separate configuration, message scanning, and reporting into bot components.

> **Status:** The scripts in `new/` now share SQLite storage, require operator and approved-group allowlists, and avoid storing message text or account identifiers. The repository still contains several independent experiments and is not a certified or deployment-ready service. Review the operational requirements in [`new/README.md`](./new/README.md) before any real use.

## What it is designed to do

1. **Configure sources and keywords** — an operator submits a Telegram group link and keywords to monitor.
2. **Scan messages** — a worker checks messages in configured groups for keyword matches.
3. **Send and review alerts** — matches are sent to a configured Telegram chat; operators can review saved reports.

The goal is to help authorized teams review public or otherwise approved Telegram content. It is not intended for private-chat monitoring, covert surveillance, or collecting sensitive personal information.

## Components in this prototype

The closest implementation is in [`new/`](./new/):

| Component | File | Current role |
|---|---|---|
| Controller | [`controller_bot.py`](./new/controller_bot.py) | Allows configured operators to create and delete keyword rules for pre-approved numeric group IDs. |
| Observer | [`observer_bot.py`](./new/observer_bot.py) | Checks text in allowlisted groups and sends minimal match alerts without message or account details. |
| Analyzer | [`analyzer_bot.py`](./new/analyzer_bot.py) | Gives configured operators aggregate match counts from the shared SQLite store. |

The observer currently acts as both the scanner and alert sender. All three scripts can be run together with [`run_all_bots.py`](./new/run_all_bots.py).

## Known gaps

- The updated `new/` application has focused unit tests and a pinned dependency, but the other project directories remain separate, unreviewed experiments.
- SQLite is suitable only for a single-host deployment; high availability, centralized secret management, encrypted backups, monitoring, and deployment automation are not provided.
- Operational authorization, participant notice, legal review, access reviews, backup/restore drills, incident response, and retention verification must be completed by the deploying organization.
- No production deployment has been tested or certified. Validate Telegram bot visibility and permissions, connectivity recovery, alert delivery, shutdown, and database failure behavior in a non-production environment first.

Because of these gaps, the README describes the project's goal—not a fully working production system.

## Credentials and setup

Use your own Telegram credentials:

- Create bot tokens with [@BotFather](https://t.me/BotFather). Use a separate token for each bot.
- For scripts using Telethon/MTProto, create your own `API_ID` and `API_HASH` at [my.telegram.org](https://my.telegram.org). These are app credentials and are separate from bot tokens.

The `new/` scripts expect these environment variables:

- `CONTROLLER_BOT_TOKEN`
- `OBSERVER_BOT_TOKEN`
- `ANALYZER_BOT_TOKEN`
- `ALERT_CHAT_ID`
- `CHAT_ID_LOOKUP_BOT_TOKEN` (only for optional chat-ID helper scripts)

Set environment variables through your shell or hosting provider. The checked-in `.env.example` files are examples only; the scripts do not automatically load them. Never put real tokens, API hashes, account sessions, or collected data in source control.

For folder-specific notes, see [`new/README.md`](./new/README.md) and [`tele-osint/README.md`](./tele-osint/README.md). Other directories contain separate experiments and older project versions; they are not components of one integrated application.

## Responsible use and privacy

Only monitor chats and channels you are authorized to process, and provide appropriate notice and obtain any required consent. Minimize the information collected, restrict alert/report access, set a retention period, and follow applicable laws and Telegram's terms. Do not use this software to target individuals or access private chats.

## GitHub and ignored files

The [`.gitignore`](./.gitignore) files help keep local credentials, Telegram sessions, logs, databases, and generated task/flag data out of Git. They do not remove files already committed. Before pushing, inspect `git status --short` and the staged file list, and confirm no secrets or private data are included.

## License

Released under the [MIT License](./LICENSE). Replace the copyright-holder placeholder in `LICENSE` before publishing.
