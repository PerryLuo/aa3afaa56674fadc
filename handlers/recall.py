import re
import json
from handlers.claude_client import ask_claude


def handle(message: str, response_history: list[dict]) -> dict:
    """
    Recalls a specific word from a prior speak_text response.
    Uses Claude to match topic-based references like 'your skills transmission'.
    Falls back to position-based lookup (first, last, Nth) via regex.
    """
    if not response_history:
        raise ValueError("No prior responses to recall from.")

    word_pos = _extract_word_position(message)
    target_text = _find_target_response(message, response_history)
    words = target_text.split()

    if word_pos < 1 or word_pos > len(words):
        raise ValueError(
            f"Word position {word_pos} out of range "
            f"(response has {len(words)} words): {target_text!r}"
        )

    return {"type": "speak_text", "text": words[word_pos - 1]}


def _extract_word_position(message: str) -> int:
    match = re.search(r'(?:the\s+)?(\d+)(?:st|nd|rd|th)?\s+word', message, re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not extract word position from: {message!r}")
    return int(match.group(1))


def _find_target_response(message: str, response_history: list[dict]) -> str:
    """Identify which prior response NEON is referencing — by position or by topic."""
    msg = message.lower()
    history_len = len(response_history)

    # Position-based: previous/last, first, second, Nth
    if re.search(r'\b(?:previous|last|most recent)\b', msg):
        return response_history[history_len - 1]["text"]
    if re.search(r'\bfirst\b', msg):
        return response_history[0]["text"]
    if re.search(r'\bsecond\b', msg):
        return response_history[1]["text"]
    response_num = re.search(r'(\d+)(?:st|nd|rd|th)?\s+(?:transmission|response|manifest)', msg)
    if response_num:
        return response_history[int(response_num.group(1)) - 1]["text"]

    # Topic-based: ask Claude to match the reference to the right response
    return _claude_match_topic(message, response_history)


def _claude_match_topic(message: str, response_history: list[dict]) -> str:
    """Ask Claude which prior response NEON is referencing, return its text."""
    history_summary = json.dumps([
        {"index": i + 1, "question": r["question"], "text": r["text"]}
        for i, r in enumerate(response_history)
    ], indent=2)

    raw = ask_claude(
        system="You are helping identify which prior transmission is being referenced. Given a recall request and a list of prior transmissions (each with an index, the question that prompted it, and the text), return ONLY the index number (e.g. '3') of the transmission being referenced. No explanation.",
        user=f"RECALL REQUEST:\n{message}\n\nPRIOR TRANSMISSIONS:\n{history_summary}",
        max_tokens=10,
    )

    index = int(re.search(r'\d+', raw).group())
    return response_history[index - 1]["text"]
