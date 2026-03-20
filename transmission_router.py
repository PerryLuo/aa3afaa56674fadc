import re
from handlers import handshake, math_eval, wikipedia, resume_qa, recall


def route(message: str, resume: str, response_history: list[str]) -> dict:
    """
    Decodes incoming NEON transmission type and dispatches to the correct handler.
    Returns a JSON-serializable response dict.
    """
    transmission_type = _decode_transmission(message)
    print(f"  [relay] transmission type locked: {transmission_type!r}")

    if transmission_type == "handshake":
        return handshake.handle(message)

    elif transmission_type == "math":
        return math_eval.handle(message)

    elif transmission_type == "wikipedia":
        return wikipedia.handle(message)

    elif transmission_type == "recall":
        return recall.handle(message, response_history)

    else:  # resume_qa
        return resume_qa.handle(message, resume)


def _decode_transmission(message: str) -> str:
    msg = message.lower()

    # Handshake: frequency or authorization code
    if re.search(r'(?:respond on|press on|enter on)\s+frequency', msg):
        return "handshake"
    if re.search(r'(?:vessel\s+)?authorization code|neon code|vessel code|access code', msg):
        return "handshake"

    # Math: JS arithmetic expressions
    if re.search(r'math\.floor|math\.ceil|math\.round|math\.pow', msg):
        return "math"
    if re.search(r'(?:calculate|compute|evaluate)\s+.{0,10}[\+\-\*\/\%]', msg):
        return "math"

    # Wikipedia / knowledge archive
    if re.search(r'knowledge archive|archive entry|(?:word in|word from).{0,30}(?:entry for|article)', msg):
        return "wikipedia"

    # Recall: referencing a prior transmission
    if re.search(r'(?:recall|remember|what was).{0,30}word.{0,30}(?:previous|last|earlier|first|transmiss|response|manifest)', msg):
        return "recall"
    if re.search(r'(?:previous|last|earlier|first).{0,30}transmiss.{0,30}word', msg):
        return "recall"
    if re.search(r'speak the \d+\w*\s+word of that transmission', msg):
        return "recall"
    if re.search(r'word of (that|your|the).{0,20}transmission', msg):
        return "recall"

    # Default: crew manifest / resume Q&A
    return "resume_qa"
