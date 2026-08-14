"""Full backend smoke test: analyzer -> confidence -> store -> retrieval -> reconcile.
Runs offline. Exit code 0 iff every check passes."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.pipeline import check_memory, ingest, load_conversations
from app.qdrant_store import QdrantStore

results = []


def check(name, ok):
    results.append((name, ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")


def main():
    print("=" * 34)
    print("ContextKeeper Smoke Test")
    print("=" * 34)

    store = QdrantStore()
    records = ingest(store, load_conversations(), db_path=":memory:")

    check("Analyzer + Worth remembering", len(records) >= 2)
    pg = next((r for r in records if "postgre" in r["claim"].lower()), None)
    check("Confidence computed", bool(pg) and pg["confidence"] > 0)
    check("Qdrant/Cognee store", store._impl in ("qdrant", "keyword"))

    # Retrieval: ask about payments db, expect PostgreSQL memory back.
    hits = store.search("What database should we use for payments?")
    check("Retrieval relevant", bool(hits) and any("postgre" in h["claim"].lower() for h in hits))

    # Conflict: live convo proposes MongoDB for payments -> CONFLICT with PostgreSQL.
    out = check_memory(store, [
        {"author": "Alice", "text": "We should move payments to MongoDB."},
        {"author": "Bob", "text": "Yeah, let's use MongoDB."},
    ])
    check("Conflict detection", out["decision"] == "CONFLICT")

    # Confirm: live convo re-affirms PostgreSQL -> CONFIRM.
    out2 = check_memory(store, [
        {"author": "Sarah", "text": "Let's use PostgreSQL for payments, we need transactions."},
    ])
    check("Confirm detection", out2["decision"] == "CONFIRM")

    passed = sum(ok for _, ok in results)
    print(f"\n{passed}/{len(results)} PASS")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
