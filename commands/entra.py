import logging
from modules.auth import command

IN_LAB_GIF = "https://media1.tenor.com/m/1upEoOtHDxsAAAAC/entra.gif"
NOT_IN_LAB_GIF = "https://media1.tenor.com/m/BgPAOhJGdkEAAAAC/mac-non-penso-proprio.gif"

@command()
async def entra(update, context, username) -> None:
    """Replies with a GIF telling the user whether they are in the lab right now."""

    team_email = await context.bot_data["database"].email_from_username(username)
    if not team_email:
        logging.warning(f"commands/entra - No team email found for @{username}")
        await update.message.reply_html("Your Telegram username is not associated with a team email.")
        return

    in_lab = team_email.lower().strip() in context.bot_data["inlabClient"].inlab()
    logging.info(f"commands/entra - User @{username} is {'' if in_lab else 'not '}in the lab")

    await update.message.reply_animation(
        animation=IN_LAB_GIF if in_lab else NOT_IN_LAB_GIF,
    )
