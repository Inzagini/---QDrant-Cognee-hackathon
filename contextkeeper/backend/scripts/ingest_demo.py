"""Pre-ingest historical Slack conversations into Qdrant (+Cognee if enabled)."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import cognee_client, memory as mem
from app.pipeline import ingest, load_conversations
from app.qdrant_store import QdrantStore


def main():
    store = QdrantStore()
    convos = load_conversations()
    records = ingest(store, convos)
    print(f"Ingested {len(records)} memories (store: {store._impl}):")
    for r in records:
        print(f"  [{r['status']:9}] {r['topic']:22} -> {r['claim']} ({r['confidence']}%)")

    if cognee_client.enabled():
        async def _cog():
            for r in records:
                await cognee_client.add_memory(mem.build_document(r))
        asyncio.run(_cog())
        print("Cognee graph updated.")
    else:
        print("Cognee disabled (no LLM key) — Qdrant + SQLite only.")
    return store


if __name__ == "__main__":
    main()
