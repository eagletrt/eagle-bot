import logging
from html import escape
from modules.auth import command
from modules.quiz import get_all_quizzes

@command("Quiz")
async def quizzes(update, context, username) -> None:
    """Lists all available quizzes in the database."""

    all_quizzes = get_all_quizzes()
    if not all_quizzes:
        logging.error(f"commands/quizzes - No quizzes found for user @{username}")
        await update.message.reply_html("No quizzes found in the database.")
        return

    quiz_texts = [f"<code>/quiz {q['quiz_id']}</code> - {q['year']} {escape(str(q['class_']))}" for q in all_quizzes]

    logging.info(f"commands/quizzes - User @{username} requested correctly the list of available quizzes")
    await update.message.reply_html("<b>Available Quizzes:</b>\n" + "\n".join(quiz_texts))
