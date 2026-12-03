import logging
import os
from modules.auth import command

@command("Restart")
async def restart(update, context, username) -> None:
    """Restarts the bot (requires admin privileges); relies on the container restart policy."""

    logging.info(f"commands/restart - Restart initiated by @{username}")
    await update.message.reply_html("Restarting bot...")

    os._exit(0)
