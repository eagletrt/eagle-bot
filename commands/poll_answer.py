import logging
from modules.auth import command
from modules.quiz import log_poll_answer

@command()
async def poll_answer(update, context, username) -> None:
    """Logs a user's answer to a non-anonymous quiz poll (FSQuizLogging)."""

    answer = update.poll_answer
    if not answer.option_ids:  # vote retracted
        return

    log_poll_answer(answer.poll_id, username, answer.option_ids[0])

    logging.info(f"commands/poll_answer - User @{username} answered poll {answer.poll_id} with option {answer.option_ids[0]}")
