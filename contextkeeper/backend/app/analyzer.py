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

    if any(w in low for w in NOISE_WORDS) and not any(w in low for w in DECISION_WORDS):
        return {"topic": "small talk", "claim": "", "reason": "", "worth_remembering": False,
                "agreement": 0, "evidence": 0, "participants": participants, "status": "DISCARDED"}

    claim = _guess_claim(text)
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


def _llm(messages):
    from anthropic import Anthropic  # lazy import; only when a key exists

    client = Anthropic()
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
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            result = _llm(messages)
        except Exception:
            result = _heuristic(messages)  # ponytail: never let the demo die on the LLM
    else:
        result = _heuristic(messages)

    result["confidence"] = confidence(result.get("agreement", 0), result.get("evidence", 0))
    return result
