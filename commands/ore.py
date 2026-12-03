import logging
from modules.auth import command
from modules.inlab import InLabClient

# /ore <period> -> (per-bucket breakdown, reply when there are no hours)
BREAKDOWNS = {
    "week": (InLabClient.oreLabWeek, "You haven't spent any time in the lab this week."),
    "month": (InLabClient.oreLabMonth, "You haven't spent any time in the lab this month."),
    "year": (InLabClient.oreLabYear, "You haven't spent any time in the lab this year."),
    "season": (InLabClient.oreLabSeason, "You haven't spent any time in the lab in any season. Seriously, how did you even manage that?"),
}

def pretty_time(hours: float) -> str:
    """Format hours (float) as 'Xh Ym'."""

    h = int(hours)
    return f"{h}h {int((hours - h) * 60)}m"

@command()
async def ore(update, context, username) -> None:
    """Reports the user's lab hours: /ore [week|month|year|season|total]; no argument means this month's total."""

    database = context.bot_data["database"]
    inlab = context.bot_data["inlabClient"]
    period = context.args[0].lower() if context.args else ""

    # Look up the user's email via Database
    team_email = await database.email_from_username(username)
    if not team_email:
        logging.warning(f"commands/ore - No team email found for @{username}")
        await update.message.reply_html("Your Telegram username is not associated with a team email.")
        return

    try:
        if period in BREAKDOWNS:
            breakdown, empty_reply = BREAKDOWNS[period]
            lines = [f"<b>{bucket}:</b> {pretty_time(hours)}" for bucket, hours in breakdown(inlab, team_email).items() if hours > 0]
            response = f"This {period} you've spent:\n" + "\n".join(lines) if lines else empty_reply
        elif period == "total":
            response = f"You've spent a total of <b>{pretty_time(inlab.oreLabTotal(team_email))}</b> in the lab!"
        else:
            response = f"This month you've spent <b>{pretty_time(inlab.oreLab(team_email))}</b> in the lab!"
    except Exception:
        logging.exception(f"commands/ore - Failed to retrieve lab hours ({period or 'month'}) for @{username}")
        await update.message.reply_html("Unable to retrieve your lab hours right now.")
        return

    logging.info(f"commands/ore - Lab hours ({period or 'month'}) for @{username}: {response}")
    await update.message.reply_html(response)
