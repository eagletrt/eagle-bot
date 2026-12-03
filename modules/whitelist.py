import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

class Whitelist:
    """ Manages user whitelisting based on tags from Database. """

    def __init__(self, application):
        """ Schedule periodic refreshes; call refresh() once before relying on the whitelist. """

        self.whitelist: dict[str, list[str]] = {}
        self.bot_data = application.bot_data
        self.database = application.bot_data['database']

        cron = application.bot_data['config']['Whitelist']['cron']
        self.scheduler = AsyncIOScheduler()
        self.scheduler.add_job(self.refresh, CronTrigger.from_crontab(cron), misfire_grace_time=None)
        self.scheduler.start()

        logging.info("modules/whitelist - Whitelist initialized and refresh scheduled with cron: " + cron)

    async def refresh(self) -> None:
        """ Reload the tag cache and the members of every tag from Database. """

        tag_cache = await self.database.load_tag_cache()
        new_whitelist = await self.database.load_all_members()

        # Create @everyone by merging all members from all tags
        new_whitelist["@everyone"] = list(set().union(*new_whitelist.values()))

        # Ensure tags without members still exist as empty lists
        for tags in tag_cache.values():
            for tag in tags:
                new_whitelist.setdefault(tag, [])

        self.bot_data['tag_cache'] = tag_cache
        self.whitelist = new_whitelist

        logging.info("modules/whitelist - Whitelist cache updated from Database.")

    def is_user_whitelisted(self, username: str, tags: list[str]) -> bool:
        """ Check if a user is whitelisted for any of the provided tags (a tag may also be a plain @username). """

        username = "@" + username.lower()
        return any(tag.lower() == username or username in self.whitelist.get(tag, []) for tag in tags)

    def members_cache(self, tag: str) -> list[str]:
        """ Returns the cached members for a given tag. """

        return self.whitelist.get(tag, [])
