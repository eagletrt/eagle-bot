import logging
import re
from telegram.constants import ChatType
from modules.auth import command
from modules.reminder import DISABLED, get_minutes, save_reminder, schedule_reminder

USAGE = "Usage: <code>/reminder 30m</code>, <code>/reminder 2h</code> or <code>/reminder off</code> (minimum {})."

def parse_minutes(arg: str) -> int | None:
    """'45m' -> 45, '2h' -> 120, 'off' / '-1' -> DISABLED, anything else -> None."""

    if arg in ("off", str(DISABLED)):
        return DISABLED
    match = re.fullmatch(r"(\d+)([mh])", arg)
    if not match:
        return None
    return int(match[1]) * (60 if match[2] == "h" else 1)

@command()
async def reminder(update, context, username) -> None:
    """/reminder <Nm|Nh|off>: in private chat, remind the user every N while they are clocked in at the lab."""

    if update.effective_chat.type != ChatType.PRIVATE:
        await update.message.reply_html("This command can only be used in a private chat with the bot.")
        return

    chat_id = update.effective_chat.id
    min_reminder = context.bot_data["config"]["Settings"]["MinReminder"]
    usage = USAGE.format(min_reminder)
    if not context.args:
        minutes = get_minutes(chat_id)
        status = "disabled" if minutes == DISABLED else f"every <b>{minutes} minutes</b>"
        await update.message.reply_html(f"Your lab reminder is {status}.\n{usage}")
        return

    minutes = parse_minutes(context.args[0].lower())
    if minutes is None or (minutes != DISABLED and minutes < parse_minutes(min_reminder)):
        await update.message.reply_html(usage)
        return

    save_reminder(chat_id, username, minutes)
    schedule_reminder(context.application, chat_id, username, minutes)
    logging.info(f"commands/reminder - @{username} set the lab reminder to {minutes} minutes")

    if minutes == DISABLED:
        await update.message.reply_html("Lab reminder disabled.")
    else:
        await update.message.reply_html(f"I'll remind you every <b>{minutes} minutes</b> while you're clocked in at the lab.")
