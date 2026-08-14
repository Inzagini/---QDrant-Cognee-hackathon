"""The one pipeline: analyze -> score -> persist/retrieve -> reconcile.
Shared by the ingest script, the smoke test, and the FastAPI endpoint."""
from __future__ import annotations

import json
import os

from . import memory as mem
from .analyzer import analyze
from .qdrant_store import QdrantStore
from .reconciler import reconcile

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "historical_messages.json")


def load_conversations(path=DATA_PATH):
    with open(path) as f:
        return json.load(f)["conversations"]


def ingest(store: QdrantStore, conversations, db_path=mem.DB_PATH):
    """Analyze each conversation; store the ones worth remembering. Returns records."""
    stored = []
    for i, conv in enumerate(conversations):
        analysis = analyze(conv["messages"])
        if not analysis.get("worth_remembering"):
            continue
        rec = mem.to_memory_record(f"mem_{i:03d}", analysis)
        doc = mem.build_document(analysis)
        mem.persist(rec, doc, db_path)
        store.upsert(rec)
        stored.append(rec)
    return stored


def check_memory(store: QdrantStore, messages):
    """Live path: analyze new messages, retrieve related memory, reconcile."""
    analysis = analyze(messages)
    query = f"{analysis.get('topic', '')} {analysis.get('claim', '')}".strip() or \
        " ".join(m["text"] for m in messages)
    existing = store.search(query, limit=3)
    result = reconcile(analysis, existing)
    return {"analysis": analysis, "existing": existing, **result}
