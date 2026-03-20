import asyncio
import json
import ssl
import certifi
import websockets
from config import WEBSOCKET_URL, RESUME_PATH
import transmission_router


def load_resume() -> str:
    try:
        with open(RESUME_PATH, "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        print(f"[WARNING] Crew manifest not found at {RESUME_PATH!r} — resume transmissions will have no data")
        return ""


def reconstruct_message(fragments: list[dict]) -> str:
    """Sort signal fragments by timestamp and join words."""
    sorted_frags = sorted(fragments, key=lambda f: f["timestamp"])
    return " ".join(f["word"] for f in sorted_frags)


async def run():
    resume = load_resume()
    response_history: list[dict] = []  # tracks all speak_text responses for recall checkpoint
                                       # each entry: {"question": str, "text": str}

    ssl_ctx = ssl.create_default_context(cafile=certifi.where())
    print(f"[*] Hailing NEON station: {WEBSOCKET_URL}")
    async with websockets.connect(WEBSOCKET_URL, ssl=ssl_ctx) as ws:
        print("[*] Uplink established. Awaiting transmission...\n")

        async for raw_message in ws:
            data = json.loads(raw_message)
            msg_type = data.get("type")

            if msg_type == "challenge":
                fragments = data["message"]
                reconstructed = reconstruct_message(fragments)
                print(f"[NEON] {reconstructed!r}")

                try:
                    response = transmission_router.route(reconstructed, resume, response_history)
                except Exception as e:
                    print(f"  [ABORT] Transmission handler failure: {e}")
                    break

                # Track speak_text responses for recall checkpoint
                if response["type"] == "speak_text":
                    response_history.append({"question": reconstructed, "text": response["text"]})

                print(f"  [TRANSMIT] {json.dumps(response)}\n")
                await ws.send(json.dumps(response))

            elif msg_type == "success":
                print("\n[CLEARANCE GRANTED] NEON station access authorized. Welcome aboard.")
                break

            elif msg_type == "error":
                print(f"\n[REJECTED] NEON station denied entry: {data.get('message', '(no message)')}")
                break

            else:
                print(f"[?] Unknown signal received: {data}")


if __name__ == "__main__":
    asyncio.run(run())
