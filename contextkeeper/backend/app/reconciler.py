"""Compare a new memory candidate against retrieved existing memories.

Deterministic rules. The outcome is a decision string + explanation, never an
automatic mutation of stored memory (MVP flags, humans decide).
"""
from __future__ import annotations

NEW = "NEW"
CONFIRM = "CONFIRM"
CONTESTED = "CONTESTED"
CONFLICT = "CONFLICT"
SUPERSEDE = "SUPERSEDE"

HIGH_CONFIDENCE = 70.0


def _claim_key(claim: str) -> str:
    # ponytail: compare on the last meaningful word ("Use PostgreSQL" -> "postgresql").
    # Good enough to tell postgres from mongo; upgrade to embeddings if topics collide.
    return (claim or "").strip().lower().split()[-1] if claim else ""


def reconcile(new_memory: dict, existing_memories: list) -> dict:
    """new_memory: analyzer dict. existing_memories: list of dicts (topic/claim/
    confidence/status), best-match first. Returns {decision, explanation, matched}."""

    # Explicit supersede signal in the new discussion.
    text = " ".join(str(new_memory.get(k, "")) for k in ("claim", "reason", "topic")).lower()
    superseding = "previously" in text or "used to" in text or "move to" in text

    if not existing_memories:
        if new_memory.get("status") == "CONTESTED":
            return _r(CONTESTED, "New discussion is unresolved; nothing to reconcile against.")
        return _r(NEW, "No related organizational memory found.")

    top = existing_memories[0]
    new_key = _claim_key(new_memory.get("claim", ""))
    old_key = _claim_key(top.get("claim", ""))
    same_topic = _claim_key(new_memory.get("topic", "")) == _claim_key(top.get("topic", "")) \
        or new_memory.get("topic", "").lower() == top.get("topic", "").lower()

    if new_memory.get("status") == "CONTESTED":
        return _r(CONTESTED, "Current discussion has disagreement and no final decision.", top)

    if new_key and new_key == old_key:
        return _r(CONFIRM, f"New discussion agrees with existing decision ({top.get('claim')}).", top)

    # Different claim on the same topic = contradiction.
    if same_topic and new_key != old_key:
        if superseding:
            return _r(SUPERSEDE,
                      f"New discussion proposes replacing '{top.get('claim')}' with "
                      f"'{new_memory.get('claim')}'. Flagged for human confirmation.", top)
        if top.get("confidence", 0) >= HIGH_CONFIDENCE:
            return _r(CONFLICT,
                      f"Current discussion ({new_memory.get('claim')}) contradicts an existing "
                      f"decision ({top.get('claim')}, {top.get('confidence')}% confidence).", top)
        return _r(CONTESTED,
                  f"Differs from a low-confidence existing memory ({top.get('claim')}).", top)

    return _r(NEW, "Related memory exists but on a different topic.", top)


def _r(decision, explanation, matched=None):
    return {"decision": decision, "explanation": explanation, "matched": matched}
