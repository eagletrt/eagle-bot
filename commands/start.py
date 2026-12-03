import logging
from modules.auth import command

@command()
async def start(update, context, username) -> None:
    """Sends a greeting sticker and logs who started the bot."""

    logging.info(f"commands/start - User @{username} started the bot")
    await update.message.reply_sticker(
        sticker="CAACAgQAAxkBAAE94hJpGMjqZi9VR1ee2gbzFw7POwuNIgAC_Q8AAn7EEVD5HDWAG_q_GTYE"
    )
