"""Turn a conversation into a memory candidate.

Uses an Anthropic model when ANTHROPIC_API_KEY is set; otherwise falls back to a
deterministic keyword heuristic so the pipeline (and tests) run fully offline.
"""
from __future__ import annotations

import json
import os
import re

from .scoring import confidence

# ponytail: keep the prompt inline; one caller, no template engine.
_SYSTEM = """You extract a single organizational memory from a short team chat.
Return ONLY JSON with keys: topic, claim, reason, worth_remembering (bool),
agreement (0-100), evidence (0-100), participants (list), status
(one of ACTIVE, PROPOSED, CONTESTED, DISCARDED).
- A firm decision -> status ACTIVE.
- A proposal with no decision -> PROPOSED.
- Open disagreement / no decision -> CONTESTED.
- Small talk / noise -> worth_remembering false, status DISCARDED."""

DECISION_WORDS = ("decided", "let's use", "lets use", "we'll use", "will use",
                  "go with", "we use", "chosen", "official", "agreed to use")
UNCERTAIN_WORDS = ("maybe", "not sure", "no idea", "?", "perhaps", "might", "unsure")
NOISE_WORDS = ("lunch", "coffee", "weekend", "hello", "hi ", "thanks", "birthday")


def _heuristic(messages):
    text = " ".join(m["text"] for m in messages)
    low = text.lower()
    participants = sorted({m["author"] for m in messages})

    claim = _guess_claim(text)
    has_topic = any(t in low for t in _TECHS)

    # Noise only when there's nothing substantive to remember. A single "hello"
    # next to a real tech decision must NOT discard the whole batch.
    if not has_topic and any(w in low for w in NOISE_WORDS) \
            and not any(w in low for w in DECISION_WORDS):
        return {"topic": "small talk", "claim": "", "reason": "", "worth_remembering": False,
                "agreement": 0, "evidence": 0, "participants": participants, "status": "DISCARDED"}

    uncertain = any(w in low for w in UNCERTAIN_WORDS)
    decided = any(w in low for w in DECISION_WORDS)

    if decided:
        status, agreement = "ACTIVE", 90
    elif uncertain:
        status, agreement = "CONTESTED", 30
    else:
        status, agreement = "PROPOSED", 60

    return {
        "topic": _guess_topic(low),
        "claim": claim,
        "reason": _guess_reason(text),
        "worth_remembering": True,
        "agreement": agreement,
        "evidence": min(100, 40 + 15 * len(messages)),
        "participants": participants,
        "status": status,
    }


_TECHS = ["postgresql", "postgres", "mongodb", "mysql", "sqlite", "redis",
          "react", "vue", "kafka", "rabbitmq"]


def _guess_claim(text):
    for t in _TECHS:
        if t in text.lower():
            return f"Use {t.capitalize()}"
    return text.strip()[:80]


def _guess_topic(low):
    if any(k in low for k in ("database", "postgres", "mongo", "mysql", "sqlite")):
        return "database choice"
    if any(k in low for k in ("react", "vue", "frontend")):
        return "frontend framework"
    return "general"


def _guess_reason(text):
    m = re.search(r"because ([^.?!]+)", text, re.I)
    return m.group(1).strip() if m else ""


# Build the Anthropic client ONCE. If the key is missing or the installed
# anthropic/httpx versions are incompatible, _CLIENT stays None and we never
# retry it — no per-message latency on a broken client.
_CLIENT = None
if os.getenv("ANTHROPIC_API_KEY"):
    try:
        from anthropic import Anthropic
        _CLIENT = Anthropic()
    except Exception as e:
        print(f"[analyzer] LLM disabled ({type(e).__name__}); using heuristic. {e}")


def _llm(messages):
    client = _CLIENT
    convo = "\n".join(f"{m['author']}: {m['text']}" for m in messages)
    resp = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=500,
        system=_SYSTEM,
        messages=[{"role": "user", "content": convo}],
    )
    raw = resp.content[0].text
    raw = raw[raw.find("{"): raw.rfind("}") + 1]
    return json.loads(raw)


def analyze(messages):
    """messages: list of {author, text}. Returns dict incl. computed confidence."""
    if _CLIENT is not None:
        try:
            result = _llm(messages)
        except Exception:
            result = _heuristic(messages)  # ponytail: never let the demo die on the LLM
    else:
        result = _heuristic(messages)

    result["confidence"] = confidence(result.get("agreement", 0), result.get("evidence", 0))
    return result
