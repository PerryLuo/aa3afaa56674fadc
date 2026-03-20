import os
from dotenv import load_dotenv

load_dotenv()

NEON_CODE = "aa3afaa56674fadc"
WEBSOCKET_URL = "wss://neonhealth.software/agent-puzzle/challenge"
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
RESUME_PATH = "resume.txt"
CLAUDE_MODEL = "claude-haiku-4-5-20251001"
