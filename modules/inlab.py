import logging
from datetime import date, datetime, timedelta
from modules.postgres import get_connection

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# Season label by the year it starts (seasons run September to August).
SEASONS = {
    2022: 'Fenice EVO | 2022-2023',
    2023: 'Hydra | 2023-2024',
    2024: 'Kraken | 2024-2025',
    2025: 'Kraken | 2025-2026',
    2026: 'Kraken EVO | 2026-2027',
}

class InLabClient:
    """ Client for the lab attendance (presenzalab) database. """

    def _sessions(self, email: str, since: date | None = None) -> list[tuple[datetime, float]]:
        """ Return (entry time, hours) for the user's valid lab sessions since `since`; open sessions count until now. """

        query = 'SELECT "entrata", "uscita" FROM "presenzalab" WHERE "email" = %s AND "isvalid" = TRUE'
        params = [email]
        if since is not None:
            query += ' AND "entrata" >= %s'
            params.append(since)

        with get_connection("DB_API") as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()

        now = datetime.now()
        logging.info(f"modules/inlab - Retrieved {len(rows)} lab sessions for user {email} since {since}")
        return [(entrata, ((uscita or now) - entrata).total_seconds() / 3600) for entrata, uscita in rows]

    def oreLab(self, email: str) -> float:
        """ Total hours this month. """

        return sum(hours for _, hours in self._sessions(email, date.today().replace(day=1)))

    def oreLabWeek(self, email: str) -> dict[str, float]:
        """ Hours per weekday (Monday..Sunday) this week. """

        today = date.today()
        per_day = dict.fromkeys(WEEKDAYS, 0.0)
        for entrata, hours in self._sessions(email, today - timedelta(days=today.weekday())):
            per_day[WEEKDAYS[entrata.weekday()]] += hours
        return per_day

    def oreLabMonth(self, email: str) -> dict[int, float]:
        """ Hours per day of the month (1..31) this month. """

        per_day = dict.fromkeys(range(1, 32), 0.0)
        for entrata, hours in self._sessions(email, date.today().replace(day=1)):
            per_day[entrata.day] += hours
        return per_day

    def oreLabYear(self, email: str) -> dict[str, float]:
        """ Hours per month (January..December) this year. """

        per_month = dict.fromkeys(MONTHS, 0.0)
        for entrata, hours in self._sessions(email, date.today().replace(month=1, day=1)):
            per_month[MONTHS[entrata.month - 1]] += hours
        return per_month

    def oreLabSeason(self, email: str) -> dict[str, float]:
        """ Hours per season (see SEASONS); sessions outside known seasons are ignored. """

        per_season = dict.fromkeys(SEASONS.values(), 0.0)
        for entrata, hours in self._sessions(email):
            start_year = entrata.year if entrata.month >= 9 else entrata.year - 1
            if start_year in SEASONS:
                per_season[SEASONS[start_year]] += hours
        return per_season

    def oreLabTotal(self, email: str) -> float:
        """ Total hours ever spent in the lab. """

        return sum(hours for _, hours in self._sessions(email))

    def inlab(self) -> list[str]:
        """ Return the emails of people currently in the lab. """

        with get_connection("DB_API") as conn:
            with conn.cursor() as cursor:
                cursor.execute('SELECT "email" FROM "presenzalab" WHERE "uscita" IS NULL ORDER BY "email"')
                rows = cursor.fetchall()

        logging.info(f"modules/inlab - Retrieved {len(rows)} active lab members")
        return [row[0].lower().strip() for row in rows]

async def usernames_in_lab(bot_data: dict) -> tuple[int, list[str]]:
    """ Return (people in the lab, Telegram usernames of those who have one). """

    emails = bot_data["inlabClient"].inlab()
    usernames = [await bot_data["database"].username_from_email(email) for email in emails]
    return len(emails), [username for username in usernames if username]
