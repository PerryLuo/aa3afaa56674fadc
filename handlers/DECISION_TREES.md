# NEON Co-Pilot — Handler Decision Trees

---

## Top-Level Router (`transmission_router.py`)

```
NEON message (reconstructed string)
        │
        ▼
_decode_transmission(message)
        │
        ├── "respond on frequency" / "authorization code"
        │       └── ► HANDSHAKE
        │
        ├── "math.floor" / "math.ceil" / "calculate ... [+-*/%]"
        │       └── ► MATH
        │
        ├── "knowledge archive" / "archive entry" / "word in ... entry for"
        │       └── ► WIKIPEDIA
        │
        ├── "recall/remember/what was ... word ... previous/last/transmiss"
        │   "speak the Nth word of that transmission"
        │   "word of (that|your|the) ... transmission"
        │       └── ► RECALL
        │
        └── (nothing matched)
                └── ► RESUME_QA (default)
```

---

## Handler A — `handshake.py`

```
message
    │
    ▼
Does "pound key" appear?
    ├── YES → pound = "#"
    └── NO  → pound = ""
    │
    ▼
Does message contain "authorization code" / "vessel code" / "neon code" / "access code"?
    ├── YES → return { enter_digits: "aa3afaa56674fadc" + pound }
    │         Example: "aa3afaa56674fadc#"
    │
    └── NO  → extract first number from message with \b(\d+)\b
                ├── number found → return { enter_digits: "<number>" + pound }
                │   Example: "8" or "8#"
                │
                └── no number → return { enter_digits: "aa3afaa56674fadc" + pound }
                                (fallback to vessel code)
```

---

## Handler B — `math_eval.py`

```
message
    │
    ▼
_extract_expression(message)
    │
    ├── regex: does message contain ": Math..." or ": (..." or ": <digit>..."?
    │       ├── YES → grab everything after the colon to end of string
    │       │         Example: "Math.floor((100 + 200) * 3 / 4) % 50"
    │       │
    │       └── NO  → ask Claude to extract the expression (fallback)
    │
    ▼
_evaluate(expr)
    │
    ├── translate JS → Python:
    │       Math.ceil  → math.ceil
    │       Math.round → round
    │       Math.abs   → abs
    │       Math.pow(a,b) → pow(a,b)
    │
    ├── replace Math.floor( → (         (remove wrapper)
    ├── replace / → //                  (integer division — avoids float precision loss)
    │       Example: "Math.floor(175732861456 / 7248) % 5068"
    │             → "(175732861456 // 7248) % 5068"
    │
    └── Python eval() → exact integer result
    │
    ▼
Does "pound key" appear in message?
    ├── YES → append "#" to result
    │         Example: "214#"
    └── NO  → return result as-is
              Example: "214"
    │
    ▼
return { enter_digits: "<result>" }
```

---

## Handler C — `wikipedia.py`

```
message
    │
    ▼
_parse_params(message)
    │
    └── ask Claude:
        "Return JSON: { title: '...', word_index: N }"
        │
        └── extract {…} from Claude response (strips code fences / extra text)
            strip quotes from title → "Hubble_Space_Telescope" not "'Hubble...'"
            Example output: title="Saturn", word_index=8
    │
    ▼
_fetch_summary(title)
    │
    └── GET https://en.wikipedia.org/api/rest_v1/page/summary/<title>
        User-Agent: neon-copilot/1.0 (...)
        follow redirects: yes
        │
        └── return response["extract"] (the plain text summary)
    │
    ▼
split summary into words by whitespace
    │
    ▼
is word_index within range?
    ├── NO  → raise ValueError
    └── YES → words[word_index - 1]
              strip non-word characters (punctuation)
              Example: "Sun," → "Sun"
    │
    ▼
return { speak_text: "<word>" }
```

---

## Handler D — `resume_qa.py`

```
message + resume
    │
    ▼
_parse_length_requirement(message)
    │
    ├── "between X and Y [total] characters" → min=X, max=Y
    ├── "exactly N [total] characters"       → min=N, max=N
    ├── "at least N [total] characters"      → min=N, max=256
    ├── "less than / no more than / under / at most N [total] characters"
    │                                         → min=1, max=N
    └── no match                             → min=None, max=None
    │
    ▼
_build_and_send_prompt(question, resume, min, max, strict=False)
    │
    ├── build length instruction:
    │       min==max  → "MUST be EXACTLY N characters"
    │       min!=max  → "MUST be between X and Y characters. Do not exceed Y."
    │       max only  → "MUST NOT exceed N characters"
    │       neither   → no instruction
    │
    ├── system prompt: "co-pilot answering from resume only, no preamble"
    └── user prompt:   resume content + NEON question + length instruction
    │
    └── ask_claude() → answer string
    │
    ▼
length constraint set?
    ├── NO  → return answer as-is
    │
    └── YES → is answer within [min, max]?
                ├── YES → proceed
                └── NO  → retry with strict=True (shorter, no explanation)
                            │
                            └── still too long after retry?
                                    └── hard truncate: answer[:max].rsplit(' ', 1)[0]
                                        (cuts at last word boundary within limit)
    │
    ▼
return { speak_text: "<answer>" }
```

---

## Handler E — `recall.py`

```
message + response_history (list of {question, text} dicts)
    │
    ▼
response_history empty?
    └── YES → raise ValueError (nothing to recall)
    │
    ▼
_extract_word_position(message)
    │
    └── regex: "the 2nd word" / "3rd word" / "1st word"
        → extract the number → word_pos = N
    │
    ▼
_find_target_response(message, response_history)
    │
    ├── "previous" / "last" / "most recent"
    │       └── → response_history[-1]["text"]
    │
    ├── "first"
    │       └── → response_history[0]["text"]
    │
    ├── "second"
    │       └── → response_history[1]["text"]
    │
    ├── "Nth transmission/response/manifest" (numeric ordinal)
    │       └── → response_history[N-1]["text"]
    │
    └── none of the above (topic-based reference)
            └── _claude_match_topic(message, response_history)
                    │
                    ├── build JSON of all prior { index, question, text }
                    ├── ask Claude: "which index matches this recall request?"
                    ├── Claude returns: "3"
                    └── → response_history[2]["text"]
    │
    ▼
split target_text into words
    │
    ▼
is word_pos within range?
    ├── NO  → raise ValueError
    └── YES → words[word_pos - 1]
    │
    ▼
return { speak_text: "<word>" }
```

---

## Handler F — `claude_client.py`

```
ask_claude(system, user, max_tokens)
    │
    ▼
anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    │
    ▼
client.messages.create(
    model   = claude-haiku-4-5-20251001,
    system  = system prompt,
    user    = user prompt,
    max_tokens = max_tokens
)
    │
    ▼
return response.content[0].text.strip()
```

**Called by:**
- `math_eval.py` — expression extraction fallback (max_tokens=100)
- `wikipedia.py` — extract title + word_index (max_tokens=50)
- `resume_qa.py` — answer resume questions (max_tokens=300)
- `recall.py` — topic match to prior response (max_tokens=10)
