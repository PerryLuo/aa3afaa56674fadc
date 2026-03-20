import re
from config import NEON_CODE


def handle(message: str) -> dict:
    """
    Handles:
    - Frequency prompts: 'respond on frequency 4872' → enter_digits '4872'
    - Vessel ID prompts: 'enter your authorization code' → enter_digits NEON_CODE[#]
    """
    msg_lower = message.lower()
    pound = "#" if re.search(r'pound key', msg_lower) else ""

    # Authorization code / Neon Code
    if any(phrase in msg_lower for phrase in [
        "authorization code", "vessel code", "neon code", "access code"
    ]):
        return {"type": "enter_digits", "digits": NEON_CODE + pound}

    # Frequency: extract the number
    match = re.search(r'\b(\d+)\b', message)
    if match:
        return {"type": "enter_digits", "digits": match.group(1) + pound}

    # Fallback: return Neon Code
    return {"type": "enter_digits", "digits": NEON_CODE + pound}
