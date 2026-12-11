import logging

from telegram import Update
from telegram.ext import Application, ContextTypes, MessageHandler, filters

from core.config import Settings
from core.matching import find_matches
from core.storage import record_alert, tasks_for_chat

logger = logging.getLogger(__name__)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings: Settings = context.application.bot_data["settings"]
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None or chat.id not in settings.allowed_chat_ids:
        return
    text = message.text
    if not text:
        return

    for task in tasks_for_chat(settings.database_path, chat.id):
        matched = find_matches(text, task["keywords"])
        if not matched:
            continue
        # Do not persist or forward message text, usernames, or account identifiers.
        alert = (
            "Authorized-group keyword match\n"
            f"Group ID: {chat.id}\n"
            f"Matched terms: {', '.join(matched)}"
        )
        await context.bot.send_message(chat_id=settings.alert_chat_id, text=alert)
        record_alert(
            settings.database_path, task["id"], chat.id, matched, settings.retention_days
        )
        logger.info("Keyword match alert delivered for approved chat %s", chat.id)


def build_application(settings: Settings) -> Application:
    app = Application.builder().token(settings.observer_token).build()
    app.bot_data["settings"] = settings
    app.add_handler(MessageHandler(filters.TEXT & filters.ChatType.GROUPS, handle_message))
    return app
