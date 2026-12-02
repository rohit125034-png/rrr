import asyncio
import logging
from supabase import create_client
from app.config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY

logger = logging.getLogger(__name__)
supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

def _save_sync(payload: dict):
    # Use a database RPC so duplicate imports enrich missing answer/explanation
    # without resetting an admin's review status or overwriting reviewed content.
    return supabase.rpc("import_telegram_quiz", {"payload": payload}).execute()

async def save_quiz(payload: dict):
    try:
        await asyncio.to_thread(_save_sync, payload)
        logger.info(
            "Saved/imported channel=%s message=%s type=%s answer=%s",
            payload.get("source_channel_id"),
            payload.get("source_message_id"),
            payload.get("question_type"),
            payload.get("correct_answer"),
        )
        return True
    except Exception:
        logger.exception(
            "Supabase save failed for channel=%s message=%s",
            payload.get("source_channel_id"),
            payload.get("source_message_id"),
        )
        return False


def _update_poll_answer_sync(poll_id: str, correct_option_hex: str, explanation: str | None):
    return supabase.rpc(
        "update_telegram_poll_answer",
        {
            "p_poll_id": str(poll_id),
            "p_correct_option_hex": correct_option_hex,
            "p_explanation": explanation,
        },
    ).execute()

async def update_poll_answer(poll_id: str, correct_option_hex: str, explanation: str | None):
    try:
        await asyncio.to_thread(
            _update_poll_answer_sync,
            poll_id,
            correct_option_hex,
            explanation,
        )
        logger.info("Poll answer enrichment received for poll_id=%s", poll_id)
    except Exception:
        logger.exception("Could not enrich poll answer for poll_id=%s", poll_id)
