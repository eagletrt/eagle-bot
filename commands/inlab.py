import logging
from modules.auth import command
from modules.inlab import usernames_in_lab

@command()
async def inlab(update, context, username) -> None:
    """Reports who is currently in the lab."""

    # Send temporary message
    message = await update.message.reply_html("Dame n’atimo che i cato fora")

    count, usernames = await usernames_in_lab(context.bot_data)

    logging.info(f"commands/inlab - User @{username} requested correctly in-lab data: {count} people, {usernames}")

    if count == 0:
        await message.edit_text("Nobody is in the lab right now.", parse_mode='HTML')
    else:
        await message.edit_text(f"There are <b>{count}</b> people in the lab: \n{' '.join(usernames)}", parse_mode='HTML')
