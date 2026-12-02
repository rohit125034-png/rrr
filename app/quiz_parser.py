import re
from typing import Optional

# Supports:
# [ Poll : [79/100] Question? ]
# Question?
# A) Option
# - ❄ Option
# - Option
# Answer: B
# Correct Answer: Liquid state/द्रव अवस्था

POLL_HEADER = re.compile(
    r"^\s*\[\s*Poll\s*:\s*\[\s*\d+\s*/\s*\d+\s*\]\s*(.*?)\s*\]\s*$",
    re.IGNORECASE,
)

OPTION_LETTER = re.compile(
    r"^\s*(?:\(?([A-D1-4])\)?\s*[\).:\-]\s*)(.*?)\s*$",
    re.IGNORECASE,
)

OPTION_BULLET = re.compile(
    r"^\s*[-•▪◦]\s*(.*?)\s*$"
)

ANSWER_RE = re.compile(
    r"^\s*(?:correct\s*answer|answer|ans|सही\s*उत्तर|उत्तर)"
    r"\s*[:：\-]\s*(.*?)\s*$",
    re.IGNORECASE,
)

EXPLANATION_RE = re.compile(
    r"^\s*(?:explanation|व्याख्या|स्पष्टीकरण)"
    r"\s*[:：\-]\s*(.*?)\s*$",
    re.IGNORECASE,
)

def _clean_option(value: str) -> str:
    value = re.sub(r"^[❄️⭐🔹👉✅]\s*", "", value).strip()
    return value

def _answer_to_letter(answer_text: Optional[str], options: list[str]) -> Optional[str]:
    if not answer_text:
        return None

    value = answer_text.strip()

    letter_match = re.match(r"^\s*[\(\[]?([A-D1-4])[\)\].:\s-]*$", value, re.I)
    if letter_match:
        key = letter_match.group(1).upper()
        if key.isdigit():
            key = chr(ord("A") + int(key) - 1)
        return key

    normalized = re.sub(r"\s+", " ", value).casefold()
    for index, option in enumerate(options):
        if re.sub(r"\s+", " ", option).casefold() == normalized:
            return chr(ord("A") + index)

    # Sometimes answer line starts with "B. ..."
    letter_and_text = re.match(r"^\s*([A-D1-4])\s*[\).:\-]", value, re.I)
    if letter_and_text:
        key = letter_and_text.group(1).upper()
        if key.isdigit():
            key = chr(ord("A") + int(key) - 1)
        return key

    return None

def parse_text_quiz(raw_text: str) -> Optional[dict]:
    if not raw_text or not raw_text.strip():
        return None

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    if not lines:
        return None

    question_lines = []
    option_lines = []
    answer_text = None
    explanation_lines = []
    found_options = False
    in_explanation = False

    for line in lines:
        header = POLL_HEADER.match(line)
        if header and not found_options and not question_lines:
            if header.group(1).strip():
                question_lines.append(header.group(1).strip())
            continue

        answer_match = ANSWER_RE.match(line)
        if answer_match:
            answer_text = answer_match.group(1).strip()
            in_explanation = False
            continue

        explanation_match = EXPLANATION_RE.match(line)
        if explanation_match:
            in_explanation = True
            if explanation_match.group(1).strip():
                explanation_lines.append(explanation_match.group(1).strip())
            continue

        if in_explanation:
            explanation_lines.append(line)
            continue

        letter_match = OPTION_LETTER.match(line)
        if letter_match:
            found_options = True
            option_lines.append(_clean_option(letter_match.group(2)))
            continue

        bullet_match = OPTION_BULLET.match(line)
        if bullet_match:
            candidate = _clean_option(bullet_match.group(1))
            # Treat bullet lines as options only before answer/explanation
            if not found_options:
                found_options = True
            option_lines.append(candidate)
            continue

        if not found_options:
            question_lines.append(line)
        else:
            # Keep non-option text after options as part of raw source,
            # but don't silently treat it as an answer.
            pass

    # Remove empty/emoji-only options and cap at four
    option_lines = [x for x in option_lines if x][:4]
    question = "\n".join(question_lines).strip()

    if not question or len(option_lines) != 4:
        return None

    correct = _answer_to_letter(answer_text, option_lines)

    return {
        "question": question,
        "option_a": option_lines[0],
        "option_b": option_lines[1],
        "option_c": option_lines[2],
        "option_d": option_lines[3],
        "correct_answer": correct,
        "explanation": "\n".join(explanation_lines).strip() or None,
        "question_type": "text",
        "review_status": "pending" if not correct else "needs_review",
        "raw_message": raw_text,
    }
