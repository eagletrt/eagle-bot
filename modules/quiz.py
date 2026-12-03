import logging
import re
from telegram import InputMediaPhoto
from psycopg2.extras import RealDictCursor
from modules.postgres import get_connection as _get_connection

def get_connection():
    return _get_connection("DB_QUIZ")

# Question types the bot can turn into a Telegram poll.
POLL_QUESTION_TYPES = ('single-choice', 'multi-choice')

def get_quiz(quiz_id):
    """Returns a dict with keys: quiz_id, year, class_, date, status, information, or None."""
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT quiz_id, year, class AS class_, date, status, information
                FROM quiz
                WHERE quiz_id = %s
            """, (quiz_id,))
            return cur.fetchone()

def get_all_quizzes():
    """Returns list of dicts ordered by quiz_id."""
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT quiz_id, year, class AS class_, date, status, information
                FROM quiz
                ORDER BY quiz_id
            """)
            return cur.fetchall()

def get_event(event_id):
    """Returns a dict with keys: event_id, short_name, event_name, country, website, or None."""
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT event_id, short_name, event_name, country, website
                FROM events
                WHERE event_id = %s
            """, (event_id,))
            return cur.fetchone()

def get_all_events():
    """Returns list of dicts ordered by event_id."""
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT event_id, short_name, event_name, country, website
                FROM events
                ORDER BY event_id
            """)
            return cur.fetchall()

def get_question(question_id, quiz_id):
    """
    Returns the question in the context of a quiz as a dict with keys:
    id, quiz_id, text, type, position_index, or None if the quiz does not contain it.
    """
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT q.question_id AS id, qq.quiz_id, q.text, q.type, qq.position_index
                FROM quiz_questions qq
                JOIN questions q USING (question_id)
                WHERE qq.question_id = %s AND qq.quiz_id = %s
            """, (question_id, quiz_id))
            return cur.fetchone()

def get_random_question(area_code=None):
    """
    Returns a dict (id, quiz_id, text, type, position_index) for a random
    single/multi-choice question, optionally filtered by area.
    """
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            if area_code is not None:
                cur.execute("""
                    SELECT q.question_id AS id, qq.quiz_id, q.text, q.type, qq.position_index
                    FROM questions q
                    JOIN quiz_questions qq USING (question_id)
                    JOIN question_areas qa USING (question_id)
                    WHERE qa.area = %s AND q.type = ANY(%s::question_type[])
                    ORDER BY RANDOM()
                    LIMIT 1
                """, (area_code, list(POLL_QUESTION_TYPES)))
            else:
                cur.execute("""
                    SELECT q.question_id AS id, qq.quiz_id, q.text, q.type, qq.position_index
                    FROM questions q
                    JOIN quiz_questions qq USING (question_id)
                    WHERE q.type = ANY(%s::question_type[])
                    ORDER BY RANDOM()
                    LIMIT 1
                """, (list(POLL_QUESTION_TYPES),))
            return cur.fetchone()

def get_quiz_label(quiz_id):
    """Returns the quiz's event short names and year, e.g. 'FSG, FSA 2024', or '' if neither is known."""
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT q.year, string_agg(e.short_name, ', ' ORDER BY e.short_name) AS events
                FROM quiz q
                LEFT JOIN quiz_events qe ON qe.quiz_id = q.quiz_id
                LEFT JOIN events e ON e.event_id = qe.event_id
                WHERE q.quiz_id = %s
                GROUP BY q.year
            """, (quiz_id,))
            row = cur.fetchone()
    return " ".join(str(v) for v in (row['events'], row['year']) if v) if row else ""

def parse_question_id(value):
    """Parses '<question_id>-<quiz_id>' into a (question_id, quiz_id) tuple, or None if malformed."""
    match = re.fullmatch(r"(\d+)-(\d+)", value or "")
    return (int(match[1]), int(match[2])) if match else None

def get_random_valid_question(area_code=None, attempts=20):
    """
    Returns a random question that passes is_question_valid, or None.
    The attempt bound keeps an area without valid questions from looping forever.
    """
    for _ in range(attempts):
        question = get_random_question(area_code)
        if question is None or is_question_valid(question['id']):
            return question
    return None

def is_question_valid(question_id):
    """
    Validates the question based on its answers.
    A question is valid if it has:
        - Between 2 and 12 answers.
        - Exactly one correct answer.
        - All answer texts are 100 characters or less.
    """
    answers = get_question_answers(question_id)

    if not (2 <= len(answers) <= 12):
        return False

    correct_count = sum(1 for a in answers if a['is_correct'])
    if correct_count != 1:
        return False

    if not all(len(a['answer_text']) <= 100 for a in answers):
        return False

    return True

def get_question_answers(question_id):
    """Returns list of dicts with keys: answer_id, answer_text, is_correct, in display order."""
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT answer_id, answer_text, is_correct
                FROM answers
                WHERE question_id = %s
                ORDER BY answer_id
            """, (question_id,))
            return cur.fetchall()

def get_question_images(question_id):
    """
    Returns list of dicts with keys: img_id, filename, mime_type, data.
    `data` is the raw image as bytes; images whose download failed (NULL data) are skipped.
    """
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT i.img_id, i.filename, i.mime_type, i.data
                FROM question_images qi
                JOIN images i USING (img_id)
                WHERE qi.question_id = %s AND i.data IS NOT NULL
                ORDER BY i.img_id
            """, (question_id,))
            rows = cur.fetchall()
    # psycopg2 returns bytea as memoryview: convert so callers can pass it straight to Telegram.
    for row in rows:
        row['data'] = bytes(row['data'])
    return rows

def get_question_areas(question_id):
    """Returns list of area name strings."""
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT area
                FROM question_areas
                WHERE question_id = %s
                ORDER BY area
            """, (question_id,))
            return [row['area'] for row in cur.fetchall()]

def create_poll(poll_id, question_id, quiz_id, correct_option):
    """
    Inserts a poll mapping between Telegram poll ID and quiz question.
    (quiz_id, question_id) must exist in quiz_questions: pass the quiz the question was taken from.
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO polls (poll_id, quiz_id, question_id, correct_option)
                VALUES (%s, %s, %s, %s)
            """, (str(poll_id), quiz_id, question_id, correct_option))
        conn.commit()

def log_poll_answer(poll_id, username, option_index):
    """Inserts a user's answer to a poll; answered_at defaults to NOW()."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO polls_answers (poll_id, username, option_index)
                VALUES (%s, %s, %s)
            """, (str(poll_id), username, option_index))
        conn.commit()

async def send_question(bot, chat_id, thread_id, question, poll_title, is_anonymous):
    """
    Sends the question text (with its images) followed by a quiz poll, and records the poll.
    Returns False without sending anything if the question has no correct answer.
    """
    answers = get_question_answers(question['id'])
    images = get_question_images(question['id'])
    correct_indices = [i for i, a in enumerate(answers) if a['is_correct']]

    if not correct_indices:
        logging.warning(f"modules/quiz - Question {question['id']}-{question['quiz_id']} has no answers or correct answer defined.")
        return False

    if label := get_quiz_label(question['quiz_id']):
        poll_title = f"{poll_title} | {label}"

    target = {"chat_id": chat_id, "message_thread_id": thread_id}

    if len(images) == 1:
        await bot.send_photo(photo=images[0]['data'], filename=images[0]['filename'], caption=question['text'], **target)
    else:
        if images:
            await bot.send_media_group(
                media=[InputMediaPhoto(media=img['data'], filename=img['filename']) for img in images],
                **target,
            )
        await bot.send_message(text=question['text'], **target)

    message = await bot.send_poll(
        question=poll_title,
        options=[a['answer_text'] for a in answers],
        type="quiz",
        correct_option_id=correct_indices[0],
        is_anonymous=is_anonymous,
        **target,
    )

    # Store the mapping between the poll ID and the question in the database
    create_poll(message.poll.id, question['id'], question['quiz_id'], correct_indices[0])
    return True
