import logging
from html import escape
from modules.auth import command
from modules.quiz import get_question, get_question_answers, get_question_areas, parse_question_id

@command("Quiz")
async def answer(update, context, username) -> None:
    """Shows the correct answer(s) for a given question ID."""

    ids = parse_question_id(context.args[0] if context.args else None)
    if not ids:
        logging.info(f"commands/answer - Invalid question ID format from @{username}: {context.args}")
        await update.message.reply_html("Invalid question ID format. Use &lt;question_id&gt;-&lt;quiz_id&gt;.")
        return
    question_id, quiz_id = ids

    # Fetch the question and its answers from the database
    if not get_question(question_id, quiz_id):
        logging.info(f"commands/answer - Question with ID {question_id}-{quiz_id} not found for user @{username}")
        await update.message.reply_html(f"Question with ID {question_id}-{quiz_id} not found.")
        return
    answers = get_question_answers(question_id)
    areas = get_question_areas(question_id)

    # Format the answers, indicating which are correct
    answer_texts = [f"{'✅' if a['is_correct'] else '❌'} {escape(a['answer_text'])}" for a in answers]

    logging.info(f"commands/answer - User @{username} requested correctly answers for question {question_id} in quiz {quiz_id} areas ({areas})")

    await update.message.reply_html(
        f"<b>Answers for Question ID {question_id} in Quiz ID {quiz_id}:</b>\n" + "\n".join(answer_texts)
    )
