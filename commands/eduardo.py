import logging
from modules.auth import command

@command()
async def eduardo(update, context, username) -> None:
    """Sends an animation of Eduardo when the /eduardo command is used."""

    logging.info(f"commands/eduardo - User @{username} used the /eduardo command")
    await update.message.reply_animation(
        animation="https://media1.tenor.com/m/BHbYLeXUf4QAAAAC/eduardo-cinco-noches-eduardo.gif",
        caption=f"@{username} summoned Eduardo!"
    )
