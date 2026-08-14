"""Slack bot: passive memory monitor + /check-memory command.

Monitors ONE channel (TRACK_CHANNEL, the #slac-king channel). On each human
message it re-runs the reconciliation pipeline over recent messages and posts a
warning ONLY when the discussion conflicts with an existing decision — so it
stays quiet otherwise. /check-memory still works anywhere for an on-demand check.

Env: SLACK_BOT_TOKEN, SLACK_APP_TOKEN, TRACK_CHANNEL (channel id, e.g. C0123...),
     BACKEND_URL (default http://localhost:8000).
Run: python slack/bot.py

Slack app prerequisites for passive mode: Event Subscriptions on, bot subscribed
to the `message.channels` event, scope `channels:history` (already granted).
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
log = logging.getLogger("contextkeeper.bot")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
# #slac-king channel id. Hardcoded default so the bot tracks it with zero setup;
# override with TRACK_CHANNEL env if the channel changes.
TRACK_CHANNEL = os.getenv("TRACK_CHANNEL", "C0BQDAVK8SV")
app = App(token=os.environ["SLACK_BOT_TOKEN"])

# ponytail: remember the last warning we posted per channel so we don't repeat
# the same conflict on every message. In-memory; resets on restart, fine for a demo.
_last_decision = {}


def _recent_messages(client, channel_id, limit=5):
    resp = client.conversations_history(channel=channel_id, limit=limit)
    out = []
    for m in reversed(resp.get("messages", [])):
        # Skip system/joins, empty text, and the bot's OWN posts — otherwise our
        # warning text (which names the existing decision) poisons the next analysis.
        if m.get("subtype") or m.get("bot_id") or not m.get("text"):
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


def _check(client, channel_id):
    messages = _recent_messages(client, channel_id)
    if not messages:
        return None
    r = httpx.post(f"{BACKEND_URL}/api/check-memory",
                   json={"messages": messages}, timeout=10)
    return r.json()


@app.command("/check-memory")
def check_memory(ack, command, client, respond):
    ack("Memory check started...")
    result = _check(client, command["channel_id"])
    respond(_format(result) if result else "No recent messages to analyze.")


@app.event("message")
def on_message(event, client, logger):
    # Only the tracked channel; ignore bot/edited/system messages and self.
    channel = event.get("channel")
    if event.get("bot_id") or event.get("subtype") or not event.get("text"):
        return
    if not TRACK_CHANNEL:
        log.info("message in channel %s (set TRACK_CHANNEL to this id to monitor it)", channel)
        return
    if channel != TRACK_CHANNEL:
        return

    result = _check(client, channel)
    if not result:
        return
    decision = result.get("decision")
    # Warn only on real problems, and don't repeat the same one.
    if decision in ("CONFLICT", "SUPERSEDE") and _last_decision.get(channel) != decision:
        _last_decision[channel] = decision
        client.chat_postMessage(channel=channel, text=_format(result))
    elif decision not in ("CONFLICT", "SUPERSEDE"):
        _last_decision[channel] = decision  # reset so a later conflict re-alerts


if __name__ == "__main__":
    log.info("Tracking channel: %s", TRACK_CHANNEL or "(none set — discovery mode)")
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()
