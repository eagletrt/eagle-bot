import logging
from modules.auth import command

@command()
async def tags(update, context, username) -> None:
    """Replies with cached lists of tags."""

    tag_cache = context.bot_data["tag_cache"]

    logging.info(f"commands/tags - User @{username} requested tag list")

    await update.message.reply_html(
        "#️⃣ <b>Tag List</b>\n\n"
        f"<b>Areas</b>\n{', '.join(tag_cache['areas'])}\n\n"
        f"<b>Workgroups</b>\n{', '.join(tag_cache['workgroups'])}\n\n"
        f"<b>Projects</b>\n{', '.join(tag_cache['projects'])}\n\n"
        f"<b>Roles</b>\n{', '.join(tag_cache['roles'])}"
    )
