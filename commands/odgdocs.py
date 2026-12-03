import logging
from modules.auth import command
from modules.odg import get_or_create_odg, format_odgdocs

@command()
async def odgdocs(update, context, username) -> None:
    """Handles the /odgdocs command that returns a copy-paste ready version of the ODG for the docs."""

    chat_id = update.effective_chat.id
    thread_id = update.effective_message.message_thread_id

    # Fetch existing ODG for this chat/thread or create a new one
    odg_id = get_or_create_odg(chat_id, thread_id)

    logging.info(f"commands/odgdocs - User @{username} requested the ODG in chat {chat_id} thread {thread_id}")
    await update.message.reply_html(f"<b>Agenda</b>\n\n{format_odgdocs(odg_id)}")
