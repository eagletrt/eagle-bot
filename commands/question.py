import logging
from modules.auth import command
from modules.quiz import get_question, get_random_valid_question, is_question_valid, get_question_areas, parse_question_id, send_question

@command()
async def question(update, context, username) -> None:
    """Sends a quiz question as a poll: /question [<question_id>-<quiz_id> | <area>]."""

    val = context.args[0] if context.args else None

    if val is None:
        q = get_random_valid_question()
    elif ids := parse_question_id(val):
        q = get_question(*ids)
        if q and not is_question_valid(q['id']):
            q = None
    elif val.isalpha() and val.upper() in context.bot_data['areas']:
        q = get_random_valid_question(val.upper())
    else:
        logging.info(f"commands/question - Invalid parameter from @{username}: {val}")
        await update.message.reply_text("Please provide a valid question ID in the format <question_id>-<quiz_id> or a valid area name.")
        return

    if not q:
        logging.info(f"commands/question - No valid question found for parameter {val} for user @{username}")
        await update.message.reply_text("No valid question found.")
        return

    message = update.message
    sent = await send_question(
        context.bot,
        update.effective_chat.id,
        # Only forum topics take a thread ID; reply threads in plain groups would be rejected.
        message.message_thread_id if message.is_topic_message else None,
        q,
        f"Question {q['id']}-{q['quiz_id']} {q['type']}",
        is_anonymous=not context.bot_data['config']['Features']['FSQuizLogging'],
    )

    areas = get_question_areas(q['id'])
    if not sent:
        await message.reply_text(f"No valid question found for question ID {q['id']} in quiz ID {q['quiz_id']}.")
        return
    logging.info(f"commands/question - User @{username} requested question {q['id']}-{q['quiz_id']} | ({areas}) correctly")
