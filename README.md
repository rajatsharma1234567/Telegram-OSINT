**Telegram OSINT Monitoring Bot**

A prototype for monitoring **authorized Telegram groups and channels** for user-configured keywords, then reporting matches to designated operators. The project is intended to separate configuration, message scanning, and reporting into bot components.

> **Prototype status:** This repository is not production-ready. The scripts are not yet integrated into a reliable end-to-end service, and the current data formats between components do not match. Do not deploy it for real monitoring without completing the work listed below.

## What it is designed to do

1. **Configure sources and keywords** — an operator submits a Telegram group link and keywords to monitor.
2. **Scan messages** — a worker checks messages in configured groups for keyword matches.
3. **Send and review alerts** — matches are sent to a configured Telegram chat; operators can review saved reports.

The goal is to help authorized teams review public or otherwise approved Telegram content. It is not intended for private-chat monitoring, covert surveillance, or collecting sensitive personal information.

## Components in this prototype

The closest implementation is in [`new/`](./new/):

| Component | File | Current role |
|---|---|---|
| Controller | [`controller_bot.py`](./new/controller_bot.py) | Prompts for a group link and comma-separated keywords, then saves a task in `tasks.json`. |
| Observer | [`observer_bot.py`](./new/observer_bot.py) | Listens for group messages, checks configured keywords, and sends a match notification to a configured Telegram chat. |
| Analyzer | [`analyzer_bot.py`](./new/analyzer_bot.py) | Reads `flags.json` to provide reports and basic visibility controls. |

The observer currently acts as both the scanner and alert sender. A separate, reliable alert service is not yet integrated.

## Known gaps

- The controller saves tasks as a list containing group links, while the observer expects a mapping keyed by numeric chat IDs. They cannot currently share tasks reliably.
- The observer does not create the `flags.json` file that the analyzer expects.
- The controller does not yet provide keyword list, add, or delete management.
- Authentication/authorization, shared persistent storage, graceful service lifecycle, and error handling need further work.
- Automated tests, a dependency manifest, and a supported deployment process are not included.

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
