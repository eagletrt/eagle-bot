import logging
from modules.auth import command

@command()
async def tt(update, context, username) -> None:
    """Sends a photo of TermoTomas when the /tt command is used."""

    logging.info(f"commands/tt - User @{username} used the /tt command")
    with open(context.bot_data['config']['Paths']['TTImage'], "rb") as photo:
        await update.message.reply_photo(
            photo=photo,
            caption=f"@{username} summoned TermoTomas ❤️‍🔥"
        )
