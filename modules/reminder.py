import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from telegram.error import Forbidden
from modules.postgres import get_connection

DISABLED = -1

def save_reminder(chat_id: int, username: str, minutes: int) -> None:
    with get_connection("DB_NAME") as conn:
        with conn.cursor() as cur:
            cur.execute('''
                INSERT INTO reminder (chatid, username, minutes) VALUES (%s, %s, %s)
                ON CONFLICT (chatid) DO UPDATE SET username = EXCLUDED.username, minutes = EXCLUDED.minutes
            ''', (chat_id, username, minutes))

def get_minutes(chat_id: int) -> int:
    with get_connection("DB_NAME") as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT minutes FROM reminder WHERE chatid = %s', (chat_id,))
            row = cur.fetchone()
    return row[0] if row else DISABLED

async def send_reminder(application, chat_id: int, username: str) -> None:
    """Remind the user they are still clocked in, only while they are in the lab."""

    bot_data = application.bot_data
    email = await bot_data["database"].email_from_username(username)
    if not email or email.lower().strip() not in bot_data["inlabClient"].inlab():
        return

    try:
        await application.bot.send_message(chat_id, "⏰ Reminder: you're still clocked in at the lab!")
        logging.info(f"modules/reminder - Reminder sent to @{username}")
    except Forbidden:
        # User blocked the bot: stop instead of failing every interval.
        logging.warning(f"modules/reminder - @{username} blocked the bot, disabling the reminder")
        save_reminder(chat_id, username, DISABLED)
        schedule_reminder(application, chat_id, username, DISABLED)

def schedule_reminder(application, chat_id: int, username: str, minutes: int) -> None:
    """Create, replace or remove (minutes == DISABLED) the user's reminder job."""

    scheduler = application.bot_data["reminder_scheduler"]
    job_id = f"reminder-{chat_id}"
    if minutes == DISABLED:
        if scheduler.get_job(job_id):
            scheduler.remove_job(job_id)
        return
    scheduler.add_job(
        send_reminder,
        IntervalTrigger(minutes=minutes),
        id=job_id,
        replace_existing=True,
        args=[application, chat_id, username],
    )

def setup_reminders(application) -> AsyncIOScheduler:
    """Start the reminder scheduler and restore every active reminder from the database."""

    scheduler = AsyncIOScheduler()
    scheduler.start()
    application.bot_data["reminder_scheduler"] = scheduler

    with get_connection("DB_NAME") as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT chatid, username, minutes FROM reminder WHERE minutes > 0')
            rows = cur.fetchall()

    for chat_id, username, minutes in rows:
        schedule_reminder(application, chat_id, username, minutes)
    logging.info(f"modules/reminder - Scheduler started, {len(rows)} reminders restored.")
    return scheduler
