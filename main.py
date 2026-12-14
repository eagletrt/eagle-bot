import os
import logging
import sys
import tomllib
import httpx
from dataclasses import dataclass
from typing import Callable
from modules import odg as odg_store, postgres, reminder as reminder_store, shop as shop_store
from modules.database import DatabaseClient
from modules.inlab import InLabClient
from modules.logger import configure_bootstrap_logging, configure_logging, configure_logger_reporting
from modules.shlink import ShlinkAPI
from modules.whitelist import Whitelist
from telegram import Update, BotCommand
from telegram.error import BadRequest, NetworkError
from telegram.ext import Application, CommandHandler, MessageHandler, PollAnswerHandler, filters
from telegram.request import HTTPXRequest
from modules.scheduler import setup_scheduler

# Import command handlers
from commands.start import start
from commands.odg import odg
from commands.odgdocs import odgdocs
from commands.shop import shop
from commands.inlab import inlab
from commands.ore import ore
from commands.entra import entra
from commands.tags import tags
from commands.mentions import mention_handler
from commands.qr import qr
from commands.quiz import quiz
from commands.quizzes import quizzes
from commands.event import event
from commands.events import events
from commands.question import question
from commands.answer import answer
from commands.id import id
from commands.no import no
from commands.eduardo import eduardo
from commands.restart import restart
from commands.tt import tt
from commands.reminder import reminder, parse_minutes
from commands.poll_answer import poll_answer


@dataclass(frozen=True)
class CommandSpec:
    """Describes a slash command and when it should be enabled."""

    name: str
    description: str
    handler: Callable
    enabled: Callable[[dict], bool]
    publish: bool = True


COMMAND_SPECS = [
    CommandSpec("start", "Show a welcome message", start, lambda config: True, publish=False),
    CommandSpec("no", "Show a random excuse", no, lambda config: config["Features"]["Memes"], publish=False),
    CommandSpec("eduardo", "Send an animation of Eduardo", eduardo, lambda config: config["Features"]["Memes"], publish=False),
    CommandSpec(
        "tags",
        "List available tags",
        tags,
        lambda config: config["Features"]["MentionHandler"] and config["Features"]["DatabaseIntegration"] and config["Features"]["Whitelist"],
    ),
    CommandSpec("id", "Show the current chat ID and your user ID", id, lambda config: config["Features"]["IDCommand"], publish=False),
    CommandSpec("odg", "Show ODG", odg, lambda config: config["Features"]["ODGCommand"]),
    CommandSpec("odgdocs", "Show ODG for documentation", odgdocs, lambda config: config["Features"]["ODGCommand"]),
    CommandSpec("shop", "Show shop items", shop, lambda config: config["Features"]["ShopCommand"]),
    CommandSpec(
        "inlab",
        "People currently in lab",
        inlab,
        lambda config: config["Features"]["InLabIntegration"] and config["Features"]["DatabaseIntegration"],
    ),
    CommandSpec(
        "ore",
        "Your month's lab hours",
        ore,
        lambda config: config["Features"]["InLabIntegration"] and config["Features"]["DatabaseIntegration"],
    ),
    CommandSpec(
        "entra",
        "Check whether you're in the lab",
        entra,
        lambda config: config["Features"]["InLabIntegration"] and config["Features"]["DatabaseIntegration"],
        publish=False
    ),
    CommandSpec(
        "reminder",
        "Get reminded while you're clocked in at the lab",
        reminder,
        lambda config: config["Features"]["InLabIntegration"] and config["Features"]["DatabaseIntegration"],
    ),
    CommandSpec("qr", "Generate a shlink QR code", qr, lambda config: config["Features"]["QRcodeGenerator"]),
    CommandSpec("question", "Get a random question", question, lambda config: config["Features"]["FSQuiz"]),
    CommandSpec("quiz", "Fetch details for a quiz", quiz, lambda config: config["Features"]["FSQuiz"], publish=False),
    CommandSpec("quizzes", "List available quizzes", quizzes, lambda config: config["Features"]["FSQuiz"], publish=False),
    CommandSpec("event", "Show a random event", event, lambda config: config["Features"]["FSQuiz"], publish=False),
    CommandSpec("events", "Show upcoming events", events, lambda config: config["Features"]["FSQuiz"], publish=False),
    CommandSpec("answer", "Answer an open-ended question", answer, lambda config: config["Features"]["FSQuiz"], publish=False),
    CommandSpec(
        "restart",
        "Restart the bot (requires admin privileges)",
        restart,
        lambda config: config["Features"]["Whitelist"],
        publish=False
    ),
    CommandSpec("tt", "Summon TermoTomas", tt, lambda config: config["Features"]["Memes"], publish=False),
]


class RetryingHTTPXRequest(HTTPXRequest):
    """Retries a Telegram request once when the connection could not be opened."""

    async def do_request(self, *args, **kwargs):
        try:
            return await super().do_request(*args, **kwargs)
        except NetworkError as error:
            # Only connect failures: nothing reached Telegram, so a retry cannot send a message twice.
            if not isinstance(error.__cause__, (httpx.ConnectError, httpx.ConnectTimeout)):
                raise
            logging.warning("main/request - Connecting to Telegram failed (%s), retrying once.", type(error.__cause__).__name__)
            return await super().do_request(*args, **kwargs)


async def error_handler(update: object, context) -> None:
    """Log handler exceptions; network hiccups with Telegram are warnings, not errors."""

    error = context.error
    # BadRequest subclasses NetworkError in PTB but is a real error (bad payload, unreachable media URL...).
    if isinstance(error, NetworkError) and not isinstance(error, BadRequest):  # includes TimedOut
        cause = type(error.__cause__).__name__ if error.__cause__ else type(error).__name__
        logging.warning("main/error - Telegram request failed (%s): %s", cause, error)
        return
    logging.error("main/error - Unhandled exception while processing an update", exc_info=error)


def load_config(config_path: str) -> dict:
    """Load the TOML configuration file."""

    try:
        with open(config_path, "rb") as config_file:
            return tomllib.load(config_file)
    except FileNotFoundError:
        logging.error("main/main - CONFIG_PATH points to a file that does not exist: %s", config_path)
        sys.exit(1)
    except tomllib.TOMLDecodeError as error:
        logging.error("main/main - Error parsing config file %s: %s", config_path, error)
        sys.exit(1)


def validate_environment(config: dict) -> None:
    """Validate environment variables required by the enabled features."""

    # Fail closed: with the whitelist on but no database to load it from, refuse to start.
    if config["Features"]["Whitelist"] and not config["Features"]["DatabaseIntegration"]:
        logging.error("main/main - Features.Whitelist requires Features.DatabaseIntegration.")
        sys.exit(1)

    if not os.getenv("TELEGRAM_BOT_TOKEN"):
        logging.error("main/main - TELEGRAM_BOT_TOKEN environment variable is required but not set.")
        sys.exit(1)

    if config["Features"]["InLabIntegration"] and config["Features"]["DatabaseIntegration"]:
        min_reminder = config["Settings"].get("MinReminder", "")
        if not (parse_minutes(min_reminder) or 0) > 0:
            logging.error("main/main - Settings.MinReminder must be a positive duration like '30m' or '1h', got %r.", min_reminder)
            sys.exit(1)

    if config["Features"]["QRcodeGenerator"] and not os.getenv("SHLINK_API_KEY"):
        logging.error("main/main - SHLINK_API_KEY environment variable is required but not set.")
        sys.exit(1)

    db_features_enabled = any(
        config["Features"][feature]
        for feature in ["ODGCommand", "FSQuiz", "DatabaseIntegration", "InLabIntegration", "MentionHandler", "Whitelist", "ShopCommand"]
    )
    if db_features_enabled and not os.getenv("DB_PASSWORD"):
        logging.error("main/main - DB_PASSWORD environment variable is required but not set.")
        sys.exit(1)


def enabled_command_specs(config: dict) -> list[CommandSpec]:
    """Return the commands enabled by the current configuration."""

    return [spec for spec in COMMAND_SPECS if spec.enabled(config)]


def register_feature_handlers(application: Application, config: dict) -> None:
    """Register command handlers based on the active feature set."""

    for spec in enabled_command_specs(config):
        application.add_handler(CommandHandler(spec.name, spec.handler))
        logging.info("main/main - Registered /%s handler.", spec.name)

    if config["Features"]["MentionHandler"] and config["Features"]["DatabaseIntegration"] and config["Features"]["Whitelist"]:
        application.add_handler(MessageHandler((filters.TEXT | filters.CAPTION) & ~filters.COMMAND, mention_handler))
        logging.info("main/main - Mention handler registered.")

    if config["Features"]["FSQuiz"] and config["Features"]["FSQuizLogging"]:
        application.add_handler(PollAnswerHandler(poll_answer))
        logging.info("main/main - Poll answer handler registered.")


def initialize_runtime_services(application: Application, config: dict) -> None:
    """Initialize clients and caches that handlers depend on."""

    postgres.configure(config.get("Database", {}))

    if config["Features"]["ODGCommand"]:
        odg_store.create_tables()

    if config["Features"]["ShopCommand"]:
        shop_store.create_tables()

    if config["Features"]["DatabaseIntegration"]:
        database = DatabaseClient(application)
        application.bot_data["database"] = database
        logging.info("main/main - Database integration enabled.")

    if config["Features"]["InLabIntegration"] and config["Features"]["DatabaseIntegration"]:
        inlab_client = InLabClient()
        application.bot_data["inlabClient"] = inlab_client
        logging.info("main/main - InLab integration enabled.")

    if config["Features"]["QRcodeGenerator"]:
        shlink_api = ShlinkAPI(config["Settings"]["SHLINK_API_URL"], os.getenv("SHLINK_API_KEY"))
        application.bot_data["shlink_api"] = shlink_api
        logging.info("main/main - QR code generator feature enabled.")

    if config["Features"]["FSQuiz"]:
        application.bot_data["areas"] = config["Settings"]["areas"]
        logging.info("main/main - Quiz feature enabled.")

    if config["Features"]["Logger"]:
        configure_logger_reporting(config, application)
        logging.info("main/main - Logger reporting feature enabled.")

async def post_init(application: Application) -> None:
    """Load caches, start schedulers and publish the bot commands once the event loop is running."""

    config = application.bot_data["config"]

    if config['Features']['DatabaseIntegration']:
        application.bot_data["tag_cache"] = await application.bot_data['database'].load_tag_cache()
        logging.info("main/main - Tag cache initialized.")

    if config['Features']['Whitelist']:
        whitelist = Whitelist(application)
        await whitelist.refresh()
        application.bot_data["whitelist"] = whitelist
        logging.info("main/main - Whitelist feature enabled.")

    if config['Features']['InLabIntegration'] and config['Features']['DatabaseIntegration']:
        reminder_store.setup_reminders(application)
        logging.info("main/main - Lab reminders enabled.")

    if config['Features']['FSQuizScheduledSends']:
        application.bot_data["quiz_scheduler"] = setup_scheduler(application)
        logging.info("main/main - Scheduled quiz sends enabled.")

    commands = [BotCommand(spec.name, spec.description) for spec in enabled_command_specs(config) if spec.publish]
    await application.bot.set_my_commands(commands)
    logging.info("main/main - Bot commands published.")

async def post_shutdown(application: Application) -> None:
    """Stop background schedulers and close database connections after polling has stopped."""

    for scheduler in (application.bot_data.get("quiz_scheduler"), application.bot_data.get("reminder_scheduler"), getattr(application.bot_data.get("whitelist"), "scheduler", None)):
        if scheduler and scheduler.running:
            scheduler.shutdown(wait=False)

    postgres.close_all()
    logging.info("main/main - Schedulers stopped and database connections closed.")

def main() -> None:
    """Main function to set up and run the bot."""

    configure_bootstrap_logging()

    config_path = os.getenv("CONFIG_PATH")
    if not config_path:
        logging.error("main/main - CONFIG_PATH environment variable is required but not set.")
        sys.exit(1)

    config = load_config(config_path)
    validate_environment(config)

    configure_logging(config)

    application = (
        Application.builder()
        .token(os.getenv("TELEGRAM_BOT_TOKEN"))
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        # Connect covers DNS + TCP + TLS: 5s (the default) is too tight for a flaky resolver.
        .request(RetryingHTTPXRequest(connect_timeout=15, read_timeout=30, write_timeout=30))
        # Polling already retries on its own; one connection is the library default for getUpdates.
        .get_updates_request(HTTPXRequest(connection_pool_size=1, connect_timeout=15, read_timeout=30, write_timeout=30))
        .build()
    )

    logging.info("main/main - TECS started")

    # Store config in bot_data for global access
    application.bot_data["config"] = config

    initialize_runtime_services(application, config)
    register_feature_handlers(application, config)
    application.add_error_handler(error_handler)

    # Start polling
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
    logging.info("main/main - TECS ended")
