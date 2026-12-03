import logging
import httpx
from html import escape
from modules.auth import command

@command()
async def no(update, context, username) -> None:
    """Sends a message from the NAAS API and logs who used the /no command."""

    url = context.bot_data['config']['Settings']['NAAS_API_URL']

    try:
        async with httpx.AsyncClient() as client:
            api_response = await client.get(url, timeout=5)
            api_response.raise_for_status()
            reason = api_response.json().get("reason")
    except ValueError:
        logging.error("commands/no - Failed to decode JSON from NAAS API response")
        return
    except httpx.HTTPStatusError as e:
        logging.error(f"commands/no - HTTP error from NAAS API: {e}")
        return
    except httpx.RequestError as e:
        logging.error(f"commands/no - Connection error while calling NAAS API: {e}")
        return

    logging.info(f"commands/no - User @{username} used the /no command")
    await update.message.reply_html(f"@{username} wanted to say:\n{escape(str(reason))}")
