"""Turn a conversation into a memory candidate — purely deterministic.

No LLM, no network: a keyword heuristic does all the work. Fast, offline, and
reproducible, which is what the demo scenario wants.
"""
from __future__ import annotations

import re

from .scoring import confidence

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
    is_db = any(k in low for k in ("database", "db", "postgres", "mongo", "mysql", "sqlite"))
    if "payment" in low and is_db:
        return "payments database"
    if is_db:
        return "database choice"
    if any(k in low for k in ("react", "vue", "frontend")):
        return "frontend framework"
    return "general"


def _guess_reason(text):
    m = re.search(r"because ([^.?!]+)", text, re.I)
    return m.group(1).strip() if m else ""


def analyze(messages):
    """messages: list of {author, text}. Returns dict incl. computed confidence."""
    result = _heuristic(messages)
    result["confidence"] = confidence(result.get("agreement", 0), result.get("evidence", 0))
    return result
