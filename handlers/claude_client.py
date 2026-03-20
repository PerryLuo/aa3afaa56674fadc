import anthropic
from config import ANTHROPIC_API_KEY, CLAUDE_MODEL


def ask_claude(system: str, user: str, max_tokens: int = 300) -> str:
    """Send a message to Claude and return the text response."""
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return response.content[0].text.strip()
