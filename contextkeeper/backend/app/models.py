"""Core data models. Plain dataclasses — no ORM, no pydantic (YAGNI)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

# ponytail: statuses as constants, not an Enum. Enum buys nothing for 5 strings.
ACTIVE = "ACTIVE"
PROPOSED = "PROPOSED"
CONTESTED = "CONTESTED"
SUPERSEDED = "SUPERSEDED"
DISCARDED = "DISCARDED"
STATUSES = {ACTIVE, PROPOSED, CONTESTED, SUPERSEDED, DISCARDED}


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Message:
    id: str
    channel_id: str
    author: str
    text: str
    thread_id: str = ""
    timestamp: datetime = field(default_factory=_now)


@dataclass
class Memory:
    id: str
    topic: str
    claim: str
    reason: str = ""
    status: str = ACTIVE

    # Signals (0-100). confidence is derived, not set by the LLM — see scoring.py.
    confidence: float = 0.0
    agreement: float = 0.0
    evidence: float = 0.0
    recency: float = 100.0
    source_reliability: float = 100.0

    participants: list = field(default_factory=list)
    source_messages: list = field(default_factory=list)

    created_at: datetime = field(default_factory=_now)
    updated_at: datetime = field(default_factory=_now)

    def __post_init__(self):
        if self.status not in STATUSES:
            raise ValueError(f"invalid status: {self.status!r}")
