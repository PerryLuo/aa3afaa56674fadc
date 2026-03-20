import re
from handlers.claude_client import ask_claude


def handle(message: str, resume: str) -> dict:
    """
    Uses Claude to answer resume-based questions with strict character length constraints.
    """
    min_chars, max_chars = _parse_length_requirement(message)
    answer = _build_and_send_prompt(message, resume, min_chars, max_chars)

    # Validate length and retry once if out of range
    if min_chars and max_chars:
        if not (min_chars <= len(answer) <= max_chars):
            answer = _build_and_send_prompt(message, resume, min_chars, max_chars, strict=True)
        # Hard truncate as last resort if still too long
        if max_chars and len(answer) > max_chars:
            answer = answer[:max_chars].rsplit(' ', 1)[0]

    return {"type": "speak_text", "text": answer}


def _parse_length_requirement(message: str) -> tuple[int | None, int | None]:
    """Extract character length constraints from the prompt."""
    # "between X and Y characters"
    # "between X and Y [total] characters"
    between = re.search(r'between\s+(\d+)\s+and\s+(\d+)\s+(?:\w+\s+)?characters?', message, re.IGNORECASE)
    if between:
        return int(between.group(1)), int(between.group(2))

    # "exactly N [total] characters"
    exact = re.search(r'exactly\s+(\d+)\s+(?:\w+\s+)?characters?', message, re.IGNORECASE)
    if exact:
        n = int(exact.group(1))
        return n, n

    # "at least N [total] characters"
    at_least = re.search(r'at least\s+(\d+)\s+(?:\w+\s+)?characters?', message, re.IGNORECASE)
    if at_least:
        return int(at_least.group(1)), 256  # max from protocol

    # "no more than / under / at most / less than N [total] characters"
    at_most = re.search(r'(?:no more than|under|at most|less than)\s+(\d+)\s+(?:\w+\s+)?characters?', message, re.IGNORECASE)
    if at_most:
        return 1, int(at_most.group(1))

    return None, None


def _build_and_send_prompt(
    question: str,
    resume: str,
    min_chars: int | None,
    max_chars: int | None,
    strict: bool = False
) -> str:
    length_instruction = ""
    if min_chars and max_chars:
        if min_chars == max_chars:
            length_instruction = f"\n\nCRITICAL: Your response MUST be EXACTLY {min_chars} characters (count carefully)."
        else:
            length_instruction = f"\n\nCRITICAL: Your response MUST be between {min_chars} and {max_chars} characters (inclusive). Count every character carefully. If your response is too long, shorten it. Do not exceed {max_chars} characters under any circumstances."
    elif max_chars:
        length_instruction = f"\n\nCRITICAL: Your response MUST NOT exceed {max_chars} characters."

    strict_note = " Do not add any explanation, just the answer." if strict else ""

    system_prompt = (
        "You are a co-pilot speaking on behalf of a crew member. "
        "Answer questions about the crew member based ONLY on their resume. "
        "Be factual, concise, and professional. "
        "Do NOT include any preamble, explanation, or formatting — just the answer itself."
        + strict_note
    )

    user_prompt = (
        f"CREW MEMBER RESUME:\n{resume}\n\n"
        f"QUESTION FROM NEON STATION:\n{question}"
        + length_instruction
    )

    return ask_claude(system=system_prompt, user=user_prompt, max_tokens=300)
