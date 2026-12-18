import logging
from modules.auth import command
from modules.shop import get_or_create_shop, reset_shop, remove_item, remove_item_by_name, add_item, format_shop

@command()
async def shop(update, context, username) -> None:
    """Handles the /shop command: show, add (/shop <text>), remove (/shop remove <id|text>) or reset (/shop reset)."""

    chat_id = update.effective_chat.id
    thread_id = update.effective_message.message_thread_id
    args = context.args
    action = args[0].lower() if args else None

    # Fetch existing SHOP for this chat/thread or create a new one
    shop_id = get_or_create_shop(chat_id, thread_id)

    # Reset SHOP to empty; exact match so an item starting with "reset" is added, not a wipe
    if action == "reset" and len(args) == 1:
        reset_shop(shop_id)
        logging.info(f"commands/shop - User @{username} reset the shop list in chat {chat_id} thread {thread_id}")
        await update.message.set_reaction("👍")

    # Remove an item by its shown ID (1-based) or by its exact text
    elif action == "remove":
        if len(args) < 2:
            await update.message.reply_text("Please provide an item ID or name to remove.")
            return
        item_string = update.message.text.split(maxsplit=2)[2]

        if item_string.isdigit():
            item_id = int(item_string)
            if item_id < 1:
                logging.warning(f"commands/shop - User @{username} provided invalid item ID for removal in chat {chat_id} thread {thread_id}")
                await update.message.reply_text("Item ID must be a positive number.")
                return
            removed = remove_item(shop_id, item_id - 1)
            label = f"#{item_id}"
        else:
            removed = remove_item_by_name(shop_id, item_string)
            label = f"'{item_string}'"

        if removed:
            logging.info(f"commands/shop - User @{username} removed item {label} from the shop list in chat {chat_id} thread {thread_id}")
            await update.message.set_reaction("👍")
        else:
            logging.warning(f"commands/shop - User @{username} attempted to remove non-existent item {label} from the shop list in chat {chat_id} thread {thread_id}")
            await update.message.reply_text(f"Item {label} not found in the shop list.")

    # Add a new item: everything after the command, original formatting kept
    elif args:
        add_item(shop_id, update.message.text.split(maxsplit=1)[1], update.effective_user.full_name)
        logging.info(f"commands/shop - User @{username} added a new item to the shop list in chat {chat_id} thread {thread_id}")
        await update.message.set_reaction("✍")

    # Default: show the shop list
    else:
        logging.info(f"commands/shop - User @{username} requested the shop list in chat {chat_id} thread {thread_id}")
        await update.message.reply_html(f"🛒 <b>Shop List</b>\n\n{format_shop(shop_id)}")
