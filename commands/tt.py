import logging
from modules.auth import command

@command()
async def tt(update, context, username) -> None:
    """Sends a photo of TermoTomas when the /tt command is used."""

    logging.info(f"commands/tt - User @{username} used the /tt command")
    await update.message.reply_photo(
        photo="AgACAgQAAxkBAAFYssVrETzmEpkckEQGMwAB1Bjfg2LJE5oAAqgSaxsaHihQVfEImD6R-IoBAAMCAAN5AAM9BA",
        caption=f"@{username} summoned TermoTomas ❤️‍🔥"
    )
