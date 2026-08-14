"""Deterministic confidence score. The LLM supplies signals; Python does the math."""

WEIGHTS = {"agreement": 0.40, "evidence": 0.25, "recency": 0.20, "source_reliability": 0.15}


def confidence(agreement, evidence, recency=100.0, source_reliability=100.0):
    """Weighted sum of 0-100 signals -> 0-100 confidence. Clamped."""
    raw = (
        WEIGHTS["agreement"] * agreement
        + WEIGHTS["evidence"] * evidence
        + WEIGHTS["recency"] * recency
        + WEIGHTS["source_reliability"] * source_reliability
    )
    return max(0.0, min(100.0, round(raw, 1)))


def score_memory(memory):
    """Fill memory.confidence from its signals. Returns the value too."""
    memory.confidence = confidence(
        memory.agreement, memory.evidence, memory.recency, memory.source_reliability
    )
    return memory.confidence
