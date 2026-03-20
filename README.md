# NEON Co-Pilot

Autonomous AI co-pilot that authenticates with the NEON space station over WebSocket.

Built for the Neon Health technical assessment.

## Setup

```bash
pip install -r requirements.txt
```

Add your API key to `.env`:
```
ANTHROPIC_API_KEY=sk-ant-...
```

Add your resume to `resume.txt` before running.

## Run

```bash
python3 main.py
```

---

## How It Works

The co-pilot connects to NEON's WebSocket, reconstructs fragmented transmissions (sorted by
timestamp), decodes the checkpoint type via `transmission_router.py`, and responds with the
correct JSON format.

| Checkpoint | Handler | Method | Details |
|---|---|---|---|
| Handshake / Vessel ID | `handshake.py` | Pure code | [→ Decision Tree](#handshake) |
| Math expressions | `math_eval.py` | Regex extract + Python eval | [→ Decision Tree](#math) |
| Wikipedia word lookup | `wikipedia.py` | Claude + Wikipedia REST API | [→ Decision Tree](#wikipedia) |
| Resume Q&A | `resume_qa.py` | Claude API | [→ Decision Tree](#resume-qa) |
| Recall verification | `recall.py` | Regex + Claude topic match | [→ Decision Tree](#recall) |

See [`DECISION_TREES.md`](./DECISION_TREES.md) for full step-by-step logic for every handler.

---

## Project Structure

```
neon-copilot/
├── main.py                  # WebSocket loop, message reconstruction, response tracking
├── transmission_router.py   # Decodes transmission type, dispatches to correct handler
├── handlers/
│   ├── claude_client.py     # Centralized Claude API — ask_claude(system, user, max_tokens)
│   ├── handshake.py         # Frequency + vessel ID (no Claude)
│   ├── math_eval.py         # Regex extracts expression, Python eval computes it
│   ├── wikipedia.py         # Claude extracts params, Python fetches Wikipedia
│   ├── resume_qa.py         # Claude answers resume questions with length constraints
│   └── recall.py            # Position-based regex + Claude topic matching
├── resume.txt               # Your resume — fill this in before running
├── config.py                # Neon Code, API key, model settings (loads .env)
├── requirements.txt
├── DECISION_TREES.md        # Step-by-step decision trees for every handler
└── CLAUDE.md                # Full project context for Claude Code
```

---

## Handler Summaries

### Handshake — [`handlers/handshake.py`](./handlers/handshake.py)
Regex only — no Claude. Detects "pound key" → appends `#`. Returns vessel code for auth
prompts, extracts frequency number for frequency prompts.
→ [Full decision tree](./DECISION_TREES.md#handler-a--handshakepy)

### Math — [`handlers/math_eval.py`](./handlers/math_eval.py)
Regex grabs everything after the colon in NEON's message (Claude as fallback). Translates
JS math functions to Python. Uses `//` integer division instead of `/` + `math.floor` to
avoid float precision loss on large numbers. Python `eval()` computes the result exactly.
→ [Full decision tree](./DECISION_TREES.md#handler-b--math_evalpy)

### Wikipedia — [`handlers/wikipedia.py`](./handlers/wikipedia.py)
Claude extracts `{title, word_index}` from the message as JSON. Python fetches the Wikipedia
REST API summary, splits by whitespace, and returns the Nth word. Strips punctuation from
the returned word.
→ [Full decision tree](./DECISION_TREES.md#handler-c--wikipediappy)

### Resume Q&A — [`handlers/resume_qa.py`](./handlers/resume_qa.py)
Parses character length constraints from NEON's prompt (`between X and Y`, `less than N`,
etc.). Passes the question + resume to Claude with strict length instructions. Retries once
with a stricter prompt if out of range. Hard truncates at word boundary as final safety net.
→ [Full decision tree](./DECISION_TREES.md#handler-d--resume_qapy)

### Recall — [`handlers/recall.py`](./handlers/recall.py)
Two-path lookup. **Position-based:** regex matches "previous", "first", "second", "Nth
transmission" → looks up directly by index. **Topic-based:** if no position keyword matches,
sends all prior `{question, text}` pairs to Claude and asks which index the recall request
is referencing. Returns the Nth word of the matched response.
→ [Full decision tree](./DECISION_TREES.md#handler-e--recallpy)
