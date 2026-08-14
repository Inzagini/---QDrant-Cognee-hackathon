"""FastAPI backend. One real endpoint: POST /api/check-memory.

The Qdrant store is built once at startup and demo memories are pre-ingested so
/check-memory has something to reconcile against."""
from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from . import env
from .pipeline import check_memory, ingest, load_conversations
from .qdrant_store import QdrantStore

env.load()
app = FastAPI(title="ContextKeeper")
_store: QdrantStore | None = None


class Msg(BaseModel):
    author: str
    text: str


class CheckRequest(BaseModel):
    messages: list[Msg]


@app.on_event("startup")
def _boot():
    global _store
    _store = QdrantStore()
    ingest(_store, load_conversations())


@app.get("/health")
def health():
    return {"ok": True, "store": _store._impl if _store else None}


@app.post("/api/check-memory")
def check(req: CheckRequest):
    out = check_memory(_store, [m.model_dump() for m in req.messages])
    return {
        "decision": out["decision"],
        "explanation": out["explanation"],
        "matched": out.get("matched"),
        "new_claim": out["analysis"].get("claim"),
        "new_status": out["analysis"].get("status"),
        "new_topic": out["analysis"].get("topic"),
        "new_participants": out["analysis"].get("participants", []),
    }
