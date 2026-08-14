"""Minimal Slack bot: one slash command /check-memory.

Pulls the last few messages from the channel, POSTs them to the backend, and
posts the reconciliation result. Socket Mode — no public URL needed.

Env: SLACK_BOT_TOKEN, SLACK_APP_TOKEN, BACKEND_URL (default http://localhost:8000).
Run: python slack/bot.py
"""
import logging
import os
import sys

import httpx
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app import env  # noqa: E402

env.load()
logging.basicConfig(level=logging.INFO)
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
app = App(token=os.environ["SLACK_BOT_TOKEN"])


def _recent_messages(client, channel_id, limit=8):
    resp = client.conversations_history(channel=channel_id, limit=limit)
    out = []
    for m in reversed(resp.get("messages", [])):
        if m.get("subtype") or not m.get("text"):
            continue
        out.append({"author": m.get("user", "unknown"), "text": m["text"]})
    return out


def _format(result: dict) -> str:
    d = result["decision"]
    icons = {"CONFLICT": "⚠️", "SUPERSEDE": "🔁", "CONFIRM": "✅",
             "CONTESTED": "❓", "NEW": "🆕"}
    lines = [f"{icons.get(d, '•')} *{d}* — memory check",
             result["explanation"]]
    matched = result.get("matched")
    if matched:
        lines.append(
            f"\n*Existing decision:* {matched.get('claim')} "
            f"({matched.get('confidence')}% confidence, status {matched.get('status')})")
    if result.get("new_claim"):
        lines.append(f"*Current discussion:* {result['new_claim']}")
    return "\n".join(lines)


@app.command("/check-memory")
def check_memory(ack, command, client, respond):
    ack("Memory check started...")
    messages = _recent_messages(client, command["channel_id"])
    if not messages:
        respond("No recent messages to analyze.")
        return
    r = httpx.post(f"{BACKEND_URL}/api/check-memory",
                   json={"messages": messages}, timeout=30)
    respond(_format(r.json()))


if __name__ == "__main__":
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()
