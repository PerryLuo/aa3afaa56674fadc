import re
import json
import httpx
from handlers.claude_client import ask_claude


def handle(message: str) -> dict:
    title, word_index = _parse_params(message)
    summary = _fetch_summary(title)
    words = summary.split()

    if word_index < 1 or word_index > len(words):
        raise ValueError(f"Word index {word_index} out of range (article has {len(words)} words)")

    word = re.sub(r'[^\w\-]', '', words[word_index - 1])
    return {"type": "speak_text", "text": word}


def _parse_params(message: str) -> tuple[str, int]:
    raw = ask_claude(
        system='Extract the Wikipedia article title and word position from the message. Return ONLY valid JSON in this exact format: {"title": "Article Title", "word_index": N}. No explanation.',
        user=message,
        max_tokens=50,
    )
    # Extract just the JSON object — Claude sometimes adds extra text or code fences
    match = re.search(r'\{[^}]+\}', raw)
    if not match:
        raise ValueError(f"No JSON object found in Claude response: {raw!r}")
    data = json.loads(match.group())
    title = data["title"].strip("'\" ")
    return title, int(data["word_index"])


def _fetch_summary(title: str) -> str:
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{title.replace(' ', '_')}"
    response = httpx.get(url, timeout=10, follow_redirects=True, headers={"User-Agent": "neon-copilot/1.0 (https://github.com/neon-copilot; contact@example.com)"})
    response.raise_for_status()
    return response.json().get("extract", "")
