import logging
from modules.quiz import get_random_valid_question, send_question
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

async def send_scheduled_question(bot, group_id, thread_id, area_code, is_anonymous=True):
    """ Fetches a random question and sends it to the specified group and thread. """

    question = get_random_valid_question(area_code)
    if not question:
        logging.warning(f"modules/scheduler - No valid question found for area {area_code}.")
        return

    poll_title = f"Question {question['id']}-{question['quiz_id']} {question['type']} | {area_code}"
    if await send_question(bot, group_id, thread_id, question, poll_title, is_anonymous):
        logging.info(f"modules/scheduler - Scheduled question {question['id']}-{question['quiz_id']} | {area_code} sent to group {group_id} in thread {thread_id}.")

def setup_scheduler(application):
    """ Sets up and starts the scheduler for sending questions, one job per thread of every [ScheduledQuestions.*] division. """

    scheduler = AsyncIOScheduler()
    config = application.bot_data["config"]

    for division, division_config in config['ScheduledQuestions'].items():
        gen_scheduler(scheduler, application, division, division_config, config)

    scheduler.start()
    logging.info("modules/scheduler - Scheduler started.")
    return scheduler

def gen_scheduler(scheduler, application, division, division_config, config) -> None:
    """Generates scheduled jobs for a specific division based on configuration."""

    group_id = division_config["GroupID"]
    is_anonymous = not config['Features']['FSQuizLogging']

    # strict: Threads, area and Scheduling must have one entry per thread
    for thread_id, area, cron in zip(division_config["Threads"], division_config["area"], division_config["Scheduling"], strict=True):
        scheduler.add_job(
            send_scheduled_question,
            CronTrigger.from_crontab(cron),
            misfire_grace_time=None,
            args=[application.bot, group_id, thread_id, area, is_anonymous],
        )
        logging.info(f"modules/scheduler - Job scheduled for division {division}, group {group_id}, thread {thread_id}, area {area} with cron '{cron}'")
