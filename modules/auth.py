import functools
import logging
from telegram import Update
from telegram.ext import ContextTypes

def is_authorized(context: ContextTypes.DEFAULT_TYPE, username: str, whitelist_key: str) -> bool:
    """True if the whitelist is disabled or the user matches a tag in config [Whitelist][whitelist_key]."""

    config = context.bot_data['config']
    if not config['Features']['Whitelist']:
        return True
    return context.bot_data['whitelist'].is_user_whitelisted(username, config['Whitelist'][whitelist_key])

def command(whitelist_key: str = "General"):
    """Decorator for handlers: ignores edited messages, requires a username and enforces the whitelist.

    The wrapped handler is called as handler(update, context, username).
    """

    def decorator(handler):
        name = handler.__name__

        @functools.wraps(handler)
        async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
            if update.edited_message:
                return

            username = update.effective_user.username if update.effective_user else None
            if not username:
                logging.warning(f"commands/{name} - User without username attempted to use /{name}")
                # Poll answers have no message to reply to.
                if update.effective_message:
                    await update.effective_message.reply_html("You need a Telegram username to use this command.")
                return

            if not is_authorized(context, username, whitelist_key):
                logging.warning(f"commands/{name} - Unauthorized /{name} attempt by @{username}")
                return

            await handler(update, context, username)

        return wrapper
    return decorator
