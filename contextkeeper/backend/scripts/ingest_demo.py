"""Pre-ingest historical Slack conversations into Qdrant (+Cognee if enabled)."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import cognee_client, env, memory as mem
from app.pipeline import ingest, load_conversations
from app.qdrant_store import QdrantStore

env.load()  # pick up API keys from .env


def main():
    store = QdrantStore()
    convos = load_conversations()
    records = ingest(store, convos)
    print(f"Ingested {len(records)} memories (store: {store._impl}):")
    for r in records:
        print(f"  [{r['status']:9}] {r['topic']:22} -> {r['claim']} ({r['confidence']}%)")

    if cognee_client.enabled():
        docs = [mem.build_document(r) for r in records]

        async def _cog():
            await cognee_client.ingest(docs)
            # Checkpoint 4: verify the graph can answer a reasoning question.
            answer = await cognee_client.ask("Why did the team choose PostgreSQL for payments?")
            print("Cognee graph built. Q: Why PostgreSQL?\n  A:", answer)

        asyncio.run(_cog())
    else:
        print("Cognee disabled (no LLM key) — Qdrant + SQLite only.")
    return store


if __name__ == "__main__":
    main()
