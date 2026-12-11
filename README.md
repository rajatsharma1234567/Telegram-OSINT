# Telegram bot prototype

This folder contains three Telegram bot scripts:

- `controller_bot.py` accepts a group link and keyword list and writes jobs to `tasks.json`.
- `observer_bot.py` listens for messages and sends matched message details to a configured Telegram chat.
- `analyzer_bot.py` reads `flags.json` and offers reports and user-management commands.

## Status: not production-ready

These scripts are a prototype, not an integrated or production-ready service. The controller writes a list of jobs, while the observer expects a mapping keyed by numeric chat IDs; the scripts therefore do not share a compatible task format. The analyzer also relies on a `flags.json` producer that is not present here. The observer's polling lifecycle and error handling need redesign before deployment.

The observer processes group messages and forwards message content and account identifiers. Only use any future implementation with explicit authorization for the monitored groups, clear notice to participants, data minimization, access controls, retention limits, and a documented legal basis. Do not monitor private chats or collect sensitive personal data. Do not upload real task, flag, ban, log, or Telegram session files.

## Credentials and local files

Create separate Telegram bot tokens for each bot and set these environment variables in the execution environment:

- `CONTROLLER_BOT_TOKEN`
- `ANALYZER_BOT_TOKEN`
- `OBSERVER_BOT_TOKEN`
- `ALERT_CHAT_ID`
- `CHAT_ID_LOOKUP_BOT_TOKEN` (only for the optional chat-ID helper scripts)

`.env.example` lists the required names; it does not load environment variables automatically. Never commit tokens, `.env` files, account session files, or collected data. Files listed in `.gitignore` are excluded from Git by default, but verify with `git status --ignored` before pushing.

The credentials previously embedded in source must be revoked in BotFather and replaced before any public upload. Revoke Telegram account sessions from Telegram's active-sessions settings as well. If secrets or session files were already pushed, rotate/revoke them immediately and remove them from repository history; deleting the files in a later commit is not sufficient.

## Upload this folder to GitHub

Use `new` as the repository root; do not upload its parent folder, which contains other project versions and sensitive runtime files. Create an empty repository on GitHub, then run these commands from this folder in PowerShell, replacing the remote URL with your repository URL:

```powershell
git init
git add .
git status --short
# Review the staged file list and confirm it contains no .env, session, or collected-data files.
git commit -m "Add Telegram bot prototype"
git branch -M main
git remote add origin https://github.com/YOUR_ACCOUNT/YOUR_REPOSITORY.git
git push -u origin main
```

Only push after revoking the credentials that were previously present in this workspace. After GitHub contains the source, open the repository in Copilot.

## Before considering deployment

At minimum, redesign and test the shared job/flag storage, authenticate and authorize every command, handle Telegram polling and API errors safely, prevent untrusted input from entering reports, and define privacy, retention, and incident-response policies. This repository does not currently provide a supported deployment process or automated tests.
