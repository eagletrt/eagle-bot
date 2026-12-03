import logging
from modules.auth import command
from modules.odg import get_or_create_odg, reset_odg, remove_task, remove_task_by_name, add_task, format_odg

@command()
async def odg(update, context, username) -> None:
    """Handles the /odg command: show, add (/odg <text>), remove (/odg remove <id|text>) or reset (/odg reset)."""

    chat_id = update.effective_chat.id
    thread_id = update.effective_message.message_thread_id
    args = context.args
    action = args[0].lower() if args else None

    # Fetch existing ODG for this chat/thread or create a new one
    odg_id = get_or_create_odg(chat_id, thread_id)

    # Reset ODG to empty; exact match so a task starting with "reset" is added, not a wipe
    if action == "reset" and len(args) == 1:
        reset_odg(odg_id)
        logging.info(f"commands/odg - User @{username} reset the ODG in chat {chat_id} thread {thread_id}")
        await update.message.set_reaction("👍")

    # Remove a task by its shown ID (1-based) or by its exact text
    elif action == "remove":
        if len(args) < 2:
            await update.message.reply_text("Please provide a task ID or name to remove.")
            return
        task_string = update.message.text.split(maxsplit=2)[2]

        if task_string.isdigit():
            task_id = int(task_string)
            if task_id < 1:
                logging.warning(f"commands/odg - User @{username} provided invalid task ID for removal in chat {chat_id} thread {thread_id}")
                await update.message.reply_text("Task ID must be a positive number.")
                return
            removed = remove_task(odg_id, task_id - 1)
            label = f"#{task_id}"
        else:
            removed = remove_task_by_name(odg_id, task_string)
            label = f"'{task_string}'"

        if removed:
            logging.info(f"commands/odg - User @{username} removed task {label} from the ODG in chat {chat_id} thread {thread_id}")
            await update.message.set_reaction("👍")
        else:
            logging.warning(f"commands/odg - User @{username} attempted to remove non-existent task {label} from the ODG in chat {chat_id} thread {thread_id}")
            await update.message.reply_text(f"Task {label} not found in the todo list.")

    # Add a new task: everything after the command, original formatting kept
    elif args:
        add_task(odg_id, update.message.text.split(maxsplit=1)[1], update.effective_user.full_name)
        logging.info(f"commands/odg - User @{username} added a new task to the ODG in chat {chat_id} thread {thread_id}")
        await update.message.set_reaction("✍")

    # Default: show the todo list
    else:
        logging.info(f"commands/odg - User @{username} requested the ODG in chat {chat_id} thread {thread_id}")
        await update.message.reply_html(f"📝 <b>Todo List</b>\n\n{format_odg(odg_id)}")
