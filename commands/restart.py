import logging
from modules.auth import command

@command("Restart")
async def restart(update, context, username) -> None:
    """Restarts the bot (requires admin privileges); relies on the container restart policy."""

    logging.info(f"commands/restart - Restart initiated by @{username}")
    await update.message.reply_html("Restarting bot...")

    # Graceful stop: finish pending updates, mark them read on Telegram, then run post_shutdown.
    context.application.stop_running()
