import logging
from html import escape
from modules.auth import command
from modules.quiz import get_quiz

@command("Quiz")
async def quiz(update, context, username) -> None:
    """Fetches and displays details for a specific quiz."""

    if not context.args:
        logging.info(f"commands/quiz - No quiz ID provided by @{username}")
        await update.message.reply_html("Please specify a quiz ID. Usage: /quiz &lt;id&gt;")
        return
    id = context.args[0]

    # Fetch the quiz from the database and reply with its details
    quiz_entity = get_quiz(id)
    if not quiz_entity:
        logging.info(f"commands/quiz - Quiz with ID {id} not found for user @{username}")
        await update.message.reply_html(f"Quiz with ID {escape(id)} not found.")
        return

    logging.info(f"commands/quiz - User @{username} requested correctly details for quiz ID {quiz_entity['quiz_id']}")
    await update.message.reply_html(
        f"<b>Quiz ID {quiz_entity['quiz_id']}</b>\n"
        f"Year: {quiz_entity['year']}\n"
        f"Class: {escape(str(quiz_entity['class_']))}\n"
        f"Date: {quiz_entity['date']}\n"
        f"Information: {escape(str(quiz_entity['information']))}\n"
    )
