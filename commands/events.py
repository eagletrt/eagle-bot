import logging
from html import escape
from modules.auth import command
from modules.quiz import get_all_events

@command("Quiz")
async def events(update, context, username) -> None:
    """Lists all available events in the database."""

    event_list = get_all_events()
    if not event_list:
        logging.error(f"commands/events - No events found for user @{username}")
        await update.message.reply_html("No events found in the database.")
        return

    event_texts = [f"<code>/event {e['event_id']}</code> - {escape(str(e['short_name']))}" for e in event_list]

    logging.info(f"commands/events - User @{username} requested correctly the list of available events")
    await update.message.reply_html("<b>Available Events:</b>\n" + "\n".join(event_texts))
