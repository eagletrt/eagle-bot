import logging
from modules.auth import command

@command()
async def id(update, context, username) -> None:
    """Replies with the current chat ID, the user's ID and, in topics, the thread ID."""

    logging.info(f"commands/id - /id command used by @{username}")

    response_text = (
        f"<b>Chat/Group ID:</b> {update.effective_chat.id}\n"
        f"<b>User ID:</b> {update.effective_user.id}\n"
        f"<b>Username:</b> @{username}"
    )

    thread_id = update.message.message_thread_id
    if thread_id:
        response_text += f"\n<b>Thread ID:</b> {thread_id}"

    await update.message.reply_html(response_text)
