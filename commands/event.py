import logging
from html import escape
from modules.auth import command
from modules.quiz import get_event

@command("Quiz")
async def event(update, context, username) -> None:
    """Fetches and displays details for a specific event."""

    if not context.args:
        logging.info(f"commands/event - No event ID provided by @{username}")
        await update.message.reply_html("Please specify an event ID. Usage: /event &lt;id&gt;")
        return
    id = context.args[0]

    # Fetch the event from the database and reply with its details
    event_entity = get_event(id)
    if not event_entity:
        logging.info(f"commands/event - Event with ID {id} not found for user @{username}")
        await update.message.reply_html(f"Event with ID {escape(id)} not found.")
        return

    logging.info(f"commands/event - User @{username} requested correctly details for event ID {event_entity['event_id']}")
    await update.message.reply_html(
        f"<b>Event ID {event_entity['event_id']} - {escape(str(event_entity['short_name']))}</b>\n"
        f"Name: {escape(str(event_entity['event_name']))}\n"
        f"Country: {escape(str(event_entity['country']))}\n"
        f"Website: {escape(str(event_entity['website']))}"
    )
