
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from core.config import Settings
from core.storage import database_status, report_summary


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings: Settings = context.application.bot_data["settings"]
    user = update.effective_user
    chat = update.effective_chat
    if user is None or user.id not in settings.operator_ids or chat is None or chat.type != "private":
        return
    await update.effective_message.reply_text("Authorized operator. Use /status or /report.")


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings: Settings = context.application.bot_data["settings"]
    user = update.effective_user
    chat = update.effective_chat
    if user is None or user.id not in settings.operator_ids or chat is None or chat.type != "private":
        return
    summary = database_status(settings.database_path, settings.retention_days)
    await update.effective_message.reply_text(
        "Service status\n"
        f"Database integrity: {summary['database']}\n"
        f"Active rules: {summary['active_rules']}\n"
        f"Paused rules: {summary['paused_rules']}\n"
        f"Monitored groups: {summary['monitored_groups']}\n"
        f"Retained alerts: {summary['retained_alerts']}"
    )


async def report(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings: Settings = context.application.bot_data["settings"]
    user = update.effective_user
    chat = update.effective_chat
    if user is None or user.id not in settings.operator_ids or chat is None or chat.type != "private":
        return
    rows = [row for row in report_summary(settings.database_path, settings.retention_days)
            if row["chat_id"] in settings.allowed_chat_ids]
    if not rows:
        await update.effective_message.reply_text("No keyword matches in the retention window.")
        return
    lines = [
        f"Group {row['chat_id']} | {row['keyword']} | {row['matches']} matches | latest {row['latest']}"
        for row in rows
    ]
    # Keep replies within Telegram's message limit without truncating mid-entry.
    chunks: list[str] = []
    current = "Aggregate matches (no message or account data):"
    for line in lines:
        if len(current) + len(line) + 1 > 3800:
            chunks.append(current)
            current = "Aggregate matches (continued):"
        current += "\n" + line
    chunks.append(current)
    for chunk in chunks:
        await update.effective_message.reply_text(chunk)


def build_application(settings: Settings) -> Application:
    app = Application.builder().token(settings.analyzer_token).build()
    app.bot_data["settings"] = settings
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("report", report))
    return app


