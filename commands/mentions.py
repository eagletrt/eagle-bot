import logging
import re
from telegram import Update
from telegram.ext import ContextTypes
from modules.auth import is_authorized
from modules.inlab import usernames_in_lab

async def mention_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles mentions of tags and replies with member lists."""

    msg = update.message
    if not msg or not update.effective_user:
        return

    # Ensure the user has a Telegram username
    username = update.effective_user.username
    if not username:
        logging.warning("commands/mentions - User without username attempted to use mention handler")
        return

    # Find all mentions like @username or @tag (letters, digits, underscore, dot, hyphen allowed)
    text = (msg.text or msg.caption or "").lower()
    found_tags = set(re.findall(r'@[\w\.-]+', text))
    if not found_tags:
        return

    # Whitelist check, only once a tag is found so plain chat doesn't flood the logs
    if not is_authorized(context, username, "General"):
        logging.warning(f"commands/mentions - Unauthorized /mentions attempt by @{username}")
        return

    tag_cache = context.bot_data["tag_cache"]
    whitelist = context.bot_data["whitelist"]
    inlab_enabled = "inlabClient" in context.bot_data

    message = ""
    temp_message = None

    if "@inlab" in found_tags and inlab_enabled:
        temp_message = await msg.reply_html("Dame n’atimo che i cato fora")

    # Reply with the list of members of every known tag
    for tag in found_tags:
        if tag == "@inlab":
            if not inlab_enabled:
                continue
            _, members = await usernames_in_lab(context.bot_data)
        elif any(tag in tags for tags in tag_cache.values()):
            members = whitelist.members_cache(tag)
        else:
            continue

        logging.info(f"commands/mentions - User @{username} requested correctly members for tag {tag}: {members}")

        if members:
            message += f"<b>{tag}</b>:\n{' '.join(set(members))}\n\n"

    if message:
        if temp_message:
            await temp_message.edit_text(message, parse_mode='HTML')
        else:
            await msg.reply_html(message)
    elif temp_message:
        await temp_message.edit_text("Nobody is in the lab right now.", parse_mode='HTML')
