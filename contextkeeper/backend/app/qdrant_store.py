"""Qdrant-backed memory retrieval.

Uses Qdrant in-memory mode with fastembed local embeddings — no server, no keys.
If the embedding model can't be fetched (offline first run), falls back to a
keyword-overlap store so the pipeline still works. Set QDRANT_URL to use a real
server instead of in-memory.
"""
from __future__ import annotations

import os

COLLECTION = "memories"


class _KeywordStore:
    """ponytail fallback: word-overlap search. Only used if fastembed can't load."""
    def __init__(self):
        self.docs = []

    def upsert(self, memory: dict):
        self.docs.append(memory)

    def search(self, query: str, limit: int = 3):
        q = set(query.lower().split())
        scored = [(len(q & set((d["topic"] + " " + d["claim"]).lower().split())), d)
                  for d in self.docs]
        scored = [d for s, d in sorted(scored, key=lambda x: -x[0]) if s > 0]
        return scored[:limit]


class QdrantStore:
    def __init__(self):
        self._impl = None
        try:
            from qdrant_client import QdrantClient
            url = os.getenv("QDRANT_URL")
            self.client = QdrantClient(url=url) if url else QdrantClient(":memory:")
            # fastembed convenience API; downloads a small model on first use.
            self.client.set_model("BAAI/bge-small-en-v1.5")
            self._impl = "qdrant"
        except Exception as e:  # offline / no model -> keyword fallback
            print(f"[qdrant] falling back to keyword store: {e}")
            self._kw = _KeywordStore()
            self._impl = "keyword"

    def upsert(self, memory: dict):
        if self._impl == "keyword":
            return self._kw.upsert(memory)
        payload = {k: memory.get(k) for k in
                   ("memory_id", "topic", "claim", "reason", "status", "confidence")}
        self.client.add(
            collection_name=COLLECTION,
            documents=[f"{memory['topic']}. {memory['claim']}. {memory.get('reason', '')}"],
            metadata=[payload],
            ids=[abs(hash(memory["memory_id"])) % (10 ** 12)],
        )

    def search(self, query: str, limit: int = 3):
        if self._impl == "keyword":
            return self._kw.search(query, limit)
        hits = self.client.query(collection_name=COLLECTION, query_text=query, limit=limit)
        return [h.metadata for h in hits]
