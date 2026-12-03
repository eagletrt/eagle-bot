import logging
from modules.auth import command

@command()
async def qr(update, context, username) -> None:
    """Generates a shlink short URL and its QR code: /qr <URL> [custom-code]."""

    # Check if the command is used in a group where QR codes are allowed
    chat_id = str(update.effective_chat.id)
    if chat_id not in context.bot_data['config']['Whitelist']['QRcodeGroups']:
        logging.warning(f"commands/qr - Unauthorized /qr attempt in group/chat {chat_id} by @{username}")
        await update.message.reply_text("QR code generation is only allowed in E-Agle groups.")
        return

    if not context.args:
        logging.warning(f"commands/qr - User @{username} did not provide a URL for QR code generation")
        await update.message.reply_text("Please provide a URL to generate a QR code. Usage: /qr <URL> [custom-code]")
        return

    url = context.args[0]
    code = context.args[1] if len(context.args) > 1 else None

    # Ensure URL uses https://
    if url.startswith('http://'):
        url = 'https://' + url.removeprefix('http://')
    elif not url.startswith('https://'):
        url = 'https://' + url

    shlink = context.bot_data["shlink_api"]
    try:
        short_url = shlink.generate_short_url(url, code)
        qr_image = shlink.generate_qr_code(short_url)

        logging.info(f"commands/qr - Successfully generated QR code for user @{username} with URL: {short_url}")
        await update.message.reply_photo(qr_image, caption=f"Here is your short URL: {short_url}")
    except Exception as e:
        logging.error(f"commands/qr - Error generating QR code for user @{username}: {e}")
        await update.message.reply_text("An error occurred while generating the QR code. Please try again later.")
