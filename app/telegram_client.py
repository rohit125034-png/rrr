import logging
from telethon import TelegramClient, events, types
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError

from app.config import TG_API_ID, TG_API_HASH, TG_PHONE, TG_SESSION_STRING, TG_CHANNELS, HISTORY_LIMIT
from app.quiz_parser import parse_text_quiz
from app.poll_parser import parse_native_poll
from app.database import save_quiz, update_poll_answer

logger = logging.getLogger(__name__)

session = StringSession(TG_SESSION_STRING) if TG_SESSION_STRING else "telegram_quiz_session"
client = TelegramClient(
    session,
    TG_API_ID,
    TG_API_HASH,
    sequential_updates=True,
)

async def process_message(message, channel):
    try:
        parsed = parse_native_poll(message)

        if parsed is None:
            parsed = parse_text_quiz(getattr(message, "raw_text", "") or "")

        if parsed is None:
            return

        channel_id = str(getattr(channel, "id", message.chat_id))
        channel_title = getattr(channel, "title", None) or getattr(channel, "username", None)
        username = getattr(channel, "username", None)

        payload = {
            **parsed,
            "source_channel_id": channel_id,
            "source_channel_name": channel_title,
            "source_channel_username": username,
            "source_message_id": int(message.id),
            "telegram_message_date": message.date.isoformat() if message.date else None,
            "source_message_url": (
                f"https://t.me/{username}/{message.id}" if username else None
            ),
        }

        await save_quiz(payload)

    except FloodWaitError as exc:
        logger.warning("Telegram FloodWait: sleeping %s seconds", exc.seconds)
        import asyncio
        await asyncio.sleep(exc.seconds)
    except Exception:
        logger.exception("Message processing failed: message_id=%s", getattr(message, "id", None))

async def resolve_channels():
    resolved = []
    for item in TG_CHANNELS:
        try:
            entity = await client.get_entity(item)
            resolved.append(entity)
            logger.info(
                "Authorized channel resolved: %s (%s)",
                getattr(entity, "title", item),
                getattr(entity, "id", "unknown"),
            )
        except Exception:
            logger.exception("Could not access configured channel: %s", item)

    if not resolved:
        raise RuntimeError("No configured channels could be accessed by this Telegram account.")
    return resolved

async def run():
    if TG_SESSION_STRING:
        await client.connect()
        if not await client.is_user_authorized():
            raise RuntimeError("TG_SESSION_STRING is invalid or expired. Generate a fresh session string locally.")
    else:
        await client.start(phone=TG_PHONE)
    me = await client.get_me()
    logger.info("Telegram session connected as user_id=%s", me.id)

    channels = await resolve_channels()
    channel_ids = {entity.id for entity in channels}

    @client.on(events.NewMessage(chats=channels))
    async def new_message_handler(event):
        channel = await event.get_chat()
        await process_message(event.message, channel)

    @client.on(events.MessageEdited(chats=channels))
    async def edited_message_handler(event):
        # Re-process edits. Database RPC preserves existing admin decisions.
        channel = await event.get_chat()
        await process_message(event.message, channel)

    @client.on(events.Raw)
    async def poll_results_update_handler(update):
        # Telegram can push poll-result updates separately from message edits.
        # We only consume correctness that Telegram explicitly marks as correct.
        if not isinstance(update, types.UpdateMessagePoll):
            return

        poll_id = getattr(update, "poll_id", None)
        results = getattr(update, "results", None)
        if not poll_id or results is None:
            return

        correct_option_hex = None
        for result in (getattr(results, "results", None) or []):
            if getattr(result, "correct", False):
                option_bytes = getattr(result, "option", None)
                if option_bytes is not None:
                    correct_option_hex = option_bytes.hex()
                    break

        if correct_option_hex:
            await update_poll_answer(
                str(poll_id),
                correct_option_hex,
                getattr(results, "solution", None),
            )

    # Catch updates missed while the VPS was offline.
    await client.catch_up()

    # Historical import. The database uniqueness key makes reruns safe.
    for channel in channels:
        title = getattr(channel, "title", None) or str(channel.id)
        logger.info("Starting history import for %s", title)

        count = 0
        async for message in client.iter_messages(
            channel,
            limit=HISTORY_LIMIT or None,
            reverse=True,
            wait_time=1,
        ):
            await process_message(message, channel)
            count += 1

        logger.info("History scan complete for %s; scanned=%s", title, count)

    logger.info("Initial history import complete. Live monitoring is active.")
    await client.run_until_disconnected()
