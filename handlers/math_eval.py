import math
from handlers.claude_client import ask_claude


def handle(message: str) -> dict:
    pound = "#" if "pound key" in message.lower() else ""
    expr = _extract_expression(message)
    result = _evaluate(expr)
    return {"type": "enter_digits", "digits": str(result) + pound}


def _extract_expression(message: str) -> str:
    """Extract the math expression — grab everything after the last colon if present."""
    import re
    # NEON format: "...followed by the pound key: <expression>"
    colon_match = re.search(r':\s*([Mm]ath[\.\(][\s\S]+|[\(\d][\s\S]+)$', message.strip())
    if colon_match:
        return colon_match.group(1).strip()
    # Fallback: ask Claude
    return ask_claude(
        system="Extract only the complete math expression from the message. Return ONLY the raw expression — no explanation, no punctuation, no markdown. Include ALL parts of the expression including any trailing operations like % N.",
        user=message,
        max_tokens=100,
    )


def _evaluate(expr: str) -> int:
    """Translate JS math functions to Python and evaluate safely."""
    import re
    expr = re.sub(r'Math\.ceil',  'math.ceil',  expr)
    expr = re.sub(r'Math\.round', 'round',      expr)
    expr = re.sub(r'Math\.abs',   'abs',        expr)
    expr = re.sub(r'Math\.pow\(([^,]+),([^)]+)\)', r'pow(\1,\2)', expr)
    # Replace Math.floor(x / y) with (x // y) — integer division only inside Math.floor
    # to avoid float precision loss on large numbers, without breaking Math.ceil/round
    expr = _replace_floor_with_int_div(expr)
    result = eval(expr, {"__builtins__": {}}, {"math": math, "pow": pow, "abs": abs, "round": round})
    return int(result)


def _replace_floor_with_int_div(expr: str) -> str:
    """
    Replace Math.floor(...) with (...) where / inside is replaced with //.
    Tracks balanced parentheses so only the division inside Math.floor is affected.
    Math.ceil, Math.round, etc. are left untouched.
    """
    import re
    result = []
    i = 0
    while i < len(expr):
        m = re.match(r'Math\.floor\(', expr[i:])
        if m:
            start = i + m.end()
            depth = 1
            j = start
            while j < len(expr) and depth > 0:
                if expr[j] == '(':
                    depth += 1
                elif expr[j] == ')':
                    depth -= 1
                j += 1
            inner = expr[start:j - 1]
            inner = re.sub(r'(?<!/)/(?!/)', '//', inner)
            result.append('(')
            result.append(inner)
            result.append(')')
            i = j
        else:
            result.append(expr[i])
            i += 1
    return ''.join(result)
