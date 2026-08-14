"""Cognee knowledge-graph layer.

Cognee builds a graph by calling an LLM, so it needs an API key. When no key /
package is present we no-op: Qdrant gives retrieval and SQLite gives persistence,
so the demo never blocks on Cognee.

Config (env): OPENAI_API_KEY (default provider) OR ANTHROPIC_API_KEY + LLM_PROVIDER.
Cognee itself reads LLM_API_KEY; we map whichever key is set onto it.
"""
from __future__ import annotations

import os


def enabled() -> bool:
    if not _api_key():
        return False
    try:
        import cognee  # noqa: F401
        return True
    except Exception:
        return False


def _api_key():
    return os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY")


def _configure():
    """Point Cognee at whatever key is available. OpenAI by default."""
    os.environ.setdefault("LLM_API_KEY", _api_key() or "")
    if os.getenv("ANTHROPIC_API_KEY") and not os.getenv("OPENAI_API_KEY"):
        os.environ.setdefault("LLM_PROVIDER", "anthropic")
        os.environ.setdefault("LLM_MODEL", "claude-opus-4-8")


async def ingest(documents: list) -> bool:
    """Add all memory documents, then cognify ONCE (building the graph is the
    expensive LLM step — batch it). Returns True if it ran."""
    if not enabled():
        return False
    _configure()
    import cognee
    for doc in documents:
        await cognee.add(doc)
    await cognee.cognify()
    return True


async def ask(question: str, query_type: str = "INSIGHTS"):
    """Query the Cognee graph. query_type: INSIGHTS | SUMMARIES | CHUNKS.
    Returns the search results, or None if disabled."""
    if not enabled():
        return None
    _configure()
    import cognee
    from cognee.api.v1.search.search_v2 import SearchType
    return await cognee.search(
        query_type=getattr(SearchType, query_type), query_text=question)
