"""Optional Cognee knowledge-graph layer.

Cognee needs an LLM API key + setup. When unavailable we no-op: Qdrant already
provides retrieval and SQLite provides persistence, so the demo never blocks on
Cognee. Enable by installing `cognee` and setting LLM_API_KEY / ANTHROPIC_API_KEY.
"""
from __future__ import annotations

import os


def enabled() -> bool:
    if not (os.getenv("LLM_API_KEY") or os.getenv("ANTHROPIC_API_KEY") or os.getenv("OPENAI_API_KEY")):
        return False
    try:
        import cognee  # noqa: F401
        return True
    except Exception:
        return False


async def add_memory(document: str):
    """Send one memory document into Cognee and cognify. No-op if disabled."""
    if not enabled():
        return False
    import cognee
    await cognee.add(document)
    await cognee.cognify()
    return True


async def ask(question: str):
    """Query the Cognee graph. Returns None if disabled."""
    if not enabled():
        return None
    import cognee
    return await cognee.search(query_text=question)
