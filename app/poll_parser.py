from typing import Optional

def parse_native_poll(message) -> Optional[dict]:
    """
    Extract a Telegram native poll.
    Important: Telegram only marks PollAnswerVoters.correct in poll results
    after a vote/update where Telegram reveals correctness. This importer
    never votes automatically.
    """
    media_poll = getattr(message, "poll", None)
    if media_poll is None:
        return None

    poll = getattr(media_poll, "poll", None)
    results = getattr(media_poll, "results", None)

    if poll is None:
        return None

    question_obj = getattr(poll, "question", None)
    question = getattr(question_obj, "text", None) or str(question_obj or "")
    answers = getattr(poll, "answers", []) or []

    option_texts = []
    option_bytes_to_letter = {}

    for index, answer in enumerate(answers[:4]):
        text_obj = getattr(answer, "text", None)
        text = getattr(text_obj, "text", None) or str(text_obj or "")
        option_texts.append(text.strip())
        option_bytes_to_letter[getattr(answer, "option", b"")] = chr(ord("A") + index)

    # The app's current MCQ schema supports exactly four options.
    if len(option_texts) != 4 or not question.strip():
        return None

    correct_answer = None
    explanation = None

    if results is not None:
        for result in (getattr(results, "results", None) or []):
            if getattr(result, "correct", False):
                correct_answer = option_bytes_to_letter.get(
                    getattr(result, "option", b"")
                )
                if correct_answer:
                    break

        explanation = getattr(results, "solution", None)

    poll_id = getattr(poll, "id", None)
    poll_option_map = {
        getattr(answer, "option", b"").hex(): chr(ord("A") + index)
        for index, answer in enumerate(answers[:4])
    }

    return {
        "question": question.strip(),
        "option_a": option_texts[0],
        "option_b": option_texts[1],
        "option_c": option_texts[2],
        "option_d": option_texts[3],
        "correct_answer": correct_answer,
        "explanation": explanation,
        "question_type": "native_poll",
        "review_status": "pending" if not correct_answer else "needs_review",
        "poll_id": str(poll_id) if poll_id is not None else None,
        "poll_option_map": poll_option_map,
        "raw_message": getattr(message, "raw_text", None) or "",
    }
