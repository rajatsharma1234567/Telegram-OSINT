import logging

from telegram import Update
from telegram.ext import (
    Application, CommandHandler, ConversationHandler, ContextTypes, MessageHandler, filters,
)

from core.config import Settings
from core.matching import parse_keywords
from core.storage import delete_task, list_tasks, save_task, set_task_enabled

ASK_CHAT, ASK_KEYWORDS = range(2)
logger = logging.getLogger(__name__)


def _is_operator(update: Update, settings: Settings) -> bool:
    user = update.effective_user
    chat = update.effective_chat
    return (
        user is not None
        and user.id in settings.operator_ids
        and chat is not None
        and chat.type == "private"
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings: Settings = context.application.bot_data["settings"]
    if not _is_operator(update, settings):
        return
    await update.effective_message.reply_text(
        "Authorized operator. Use /newtask, /tasks, /pause <id>, /resume <id>, /deletetask <id>, or /cancel."
    )


async def new_task(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    settings: Settings = context.application.bot_data["settings"]
    if not _is_operator(update, settings):
        return ConversationHandler.END
    await update.effective_message.reply_text(
        "Enter the numeric chat ID of an approved group. Invite links are not accepted."
    )
    return ASK_CHAT


async def get_chat_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    settings: Settings = context.application.bot_data["settings"]
    if not _is_operator(update, settings):
        return ConversationHandler.END
    try:
        chat_id = int((update.effective_message.text or "").strip())
    except ValueError:
        await update.effective_message.reply_text("Enter a numeric Telegram group chat ID.")
        return ASK_CHAT
    if chat_id not in settings.allowed_chat_ids:
        await update.effective_message.reply_text("That chat ID is not in ALLOWED_CHAT_IDS.")
        return ConversationHandler.END
    context.user_data["pending_chat_id"] = chat_id
    await update.effective_message.reply_text("Enter up to 20 comma-separated keywords.")
    return ASK_KEYWORDS


async def get_keywords(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    settings: Settings = context.application.bot_data["settings"]
    if not _is_operator(update, settings):
        context.user_data.pop("pending_chat_id", None)
        return ConversationHandler.END
    try:
        keywords = parse_keywords(update.effective_message.text or "")
        chat_id = int(context.user_data["pending_chat_id"])
    except (ValueError, KeyError) as exc:
        await update.effective_message.reply_text(str(exc) or "Start again with /newtask.")
        return ConversationHandler.END
    if chat_id not in settings.allowed_chat_ids:
        await update.effective_message.reply_text("The chat is no longer in the approved allowlist.")
        return ConversationHandler.END
    task_id = save_task(settings.database_path, chat_id, keywords, update.effective_user.id)
    context.user_data.pop("pending_chat_id", None)
    await update.effective_message.reply_text(f"Monitoring rule saved (task {task_id}).")
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("pending_chat_id", None)
    await update.effective_message.reply_text("Cancelled.")
    return ConversationHandler.END


async def tasks(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings: Settings = context.application.bot_data["settings"]
    if not _is_operator(update, settings):
        return
    records = [task for task in list_tasks(settings.database_path)
               if task["chat_id"] in settings.allowed_chat_ids]
    if not records:
        await update.effective_message.reply_text("No active rules for approved groups.")
        return
    lines = [f"{item['id']}: group {item['chat_id']} ({'active' if item['enabled'] else 'paused'})"
             for item in records]
    await update.effective_message.reply_text("\n".join(lines)[:4000])


async def set_rule_status(update: Update, context: ContextTypes.DEFAULT_TYPE, enabled: bool) -> None:
    settings: Settings = context.application.bot_data["settings"]
    if not _is_operator(update, settings):
        return
    if len(context.args) != 1 or not context.args[0].isdigit():
        command = "resume" if enabled else "pause"
        await update.effective_message.reply_text(f"Usage: /{command} <numeric task id>")
        return
    task_id = int(context.args[0])
    visible_ids = {task["id"] for task in list_tasks(settings.database_path)
                   if task["chat_id"] in settings.allowed_chat_ids}
    if task_id not in visible_ids or not set_task_enabled(settings.database_path, task_id, enabled):
        await update.effective_message.reply_text("No matching task found.")
        return
    state = "resumed" if enabled else "paused"
    await update.effective_message.reply_text(f"Task {task_id} {state}.")


async def pause_rule(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await set_rule_status(update, context, False)


async def resume_rule(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await set_rule_status(update, context, True)


async def delete_rule(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings: Settings = context.application.bot_data["settings"]
    if not _is_operator(update, settings):
        return
    if len(context.args) != 1 or not context.args[0].isdigit():
        await update.effective_message.reply_text("Usage: /deletetask <numeric task id>")
        return
    task_id = int(context.args[0])
    visible_ids = {task["id"] for task in list_tasks(settings.database_path)
                   if task["chat_id"] in settings.allowed_chat_ids}
    if task_id not in visible_ids or not delete_task(settings.database_path, task_id):
        await update.effective_message.reply_text("No matching task found.")
        return
    await update.effective_message.reply_text("Task and its retained match metadata deleted.")


def build_application(settings: Settings) -> Application:
    app = Application.builder().token(settings.controller_token).build()
    app.bot_data["settings"] = settings
    conversation = ConversationHandler(
        entry_points=[CommandHandler("newtask", new_task)],
        states={
            ASK_CHAT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_chat_id)],
            ASK_KEYWORDS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_keywords)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(conversation)
    app.add_handler(CommandHandler("tasks", tasks))
    app.add_handler(CommandHandler("pause", pause_rule))
    app.add_handler(CommandHandler("resume", resume_rule))
    app.add_handler(CommandHandler("deletetask", delete_rule))
    return app
