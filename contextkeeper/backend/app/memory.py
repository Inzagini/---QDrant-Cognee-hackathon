"""Build rich memory documents and persist them (SQLite). Ties analyzer output
to a stored Memory and its Qdrant/Cognee representation."""
from __future__ import annotations

import json
import sqlite3

from .scoring import confidence

DB_PATH = "contextkeeper.db"


def build_document(analysis: dict) -> str:
    """Human-readable memory doc — what gets embedded / sent to Cognee."""
    return (
        f"Decision: {analysis.get('claim', '')}\n"
        f"Topic: {analysis.get('topic', '')}\n"
        f"Reason: {analysis.get('reason', '')}\n"
        f"Participants: {', '.join(analysis.get('participants', []))}\n"
        f"Status: {analysis.get('status', '')}\n"
        f"Confidence: {analysis.get('confidence', 0)}%"
    )


def to_memory_record(memory_id: str, analysis: dict) -> dict:
    return {
        "memory_id": memory_id,
        "topic": analysis.get("topic", ""),
        "claim": analysis.get("claim", ""),
        "reason": analysis.get("reason", ""),
        "status": analysis.get("status", "PROPOSED"),
        "confidence": analysis.get(
            "confidence", confidence(analysis.get("agreement", 0), analysis.get("evidence", 0))
        ),
        "participants": analysis.get("participants", []),
    }


def _connect(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.execute("""CREATE TABLE IF NOT EXISTS memories (
        memory_id TEXT PRIMARY KEY, topic TEXT, claim TEXT, reason TEXT,
        status TEXT, confidence REAL, participants TEXT, document TEXT)""")
    return conn


def persist(record: dict, document: str, db_path=DB_PATH):
    conn = _connect(db_path)
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO memories VALUES (?,?,?,?,?,?,?,?)",
            (record["memory_id"], record["topic"], record["claim"], record["reason"],
             record["status"], record["confidence"],
             json.dumps(record.get("participants", [])), document),
        )
    conn.close()
