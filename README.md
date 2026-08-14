# SlacKing

![SlacKing](image/Slacking_img.png)

**A memory consistency layer for teams.** It remembers decisions your team made — and when a new conversation contradicts one, it warns you with an explainable confidence score, before the mistake ships.

```
Slack conversation → LLM extraction → Qdrant semantic search → confidence scoring → conflict warning
```

## The problem

Teams re-decide the same thing twice, silently. "We use Postgres" gets said in March; someone proposes MongoDB in June and nobody remembers the first conversation. ContextKeeper catches that moment.

## Why it's novel

Not another RAG chatbot. It's a **reconciliation engine**: every new claim is compared against stored memory and classified as `NEW`, `CONFIRM`, `CONTESTED`, `CONFLICT`, or `SUPERSEDE` — with a deterministic, explainable confidence score (`0.40·agreement + 0.25·evidence + 0.20·recency + 0.15·source_reliability`), not an opaque LLM verdict. It never overwrites memory automatically — conflicts are flagged for a human to resolve.

## Stack (deep, not wide)

- **Cognee** — structured/persistent memory layer
- **Qdrant** — vector search for semantic retrieval of past decisions (local fastembed embeddings)
- **Anthropic Claude** — extracts structured decisions (topic/claim/status) from raw chat
- **FastAPI** backend + **Slack bot** (`/check-memory` slash command) as the interface
- Custom reconciliation + scoring layer tying it all together (the actual differentiator)

Fully offline-capable: no API keys needed to run, test, or demo — falls back to a deterministic heuristic analyzer and SQLite, so it never dies mid-demo.

```
         ┌──────────────────────────────────────────────┐
         │  Slack  ·  #slac-king   (passive monitor +    │   interface
         │           /check-memory slash command)        │
         └───────────────────────┬──────────────────────┘
                                 │  recent messages
                                 ▼
         ┌──────────────────────────────────────────────┐
         │  FastAPI backend   POST /api/check-memory     │   API
         └───────────────────────┬──────────────────────┘
                                 ▼
         ┌──────────────────────────────────────────────┐
         │  Analyzer   chat → {topic, claim, status,     │   extraction
         │             agreement, evidence}              │
         │             Claude · or offline heuristic     │
         └───────────────────────┬──────────────────────┘
                                 ▼
         ┌──────────────────────────────────────────────┐
         │  Qdrant     semantic search over past         │   retrieval
         │             decisions (fastembed vectors)     │
         └───────────────────────┬──────────────────────┘
                                 ▼
         ┌──────────────────────────────────────────────┐
         │  Reconciler + Scoring   NEW · CONFIRM ·        │   ★ differentiator
         │  CONTESTED · CONFLICT · SUPERSEDE             │
         │  confidence = 0.40·agr +0.25·evi +0.20·rec    │
         │               +0.15·src                       │
         └───────────────────────┬──────────────────────┘
                                 ▼
         ┌──────────────────────────────────────────────┐
         │  Cognee graph  +  SQLite   persistent memory  │   storage
         └──────────────────────────────────────────────┘
```

## Run it — 30 seconds, no keys needed

```bash
cd contextkeeper/backend
pip install -r requirements.txt
python scripts/smoke_test.py     # full pipeline, 6/6 PASS
uvicorn app.main:app --reload
curl -X POST localhost:8000/api/check-memory -H 'content-type: application/json' \
  -d '{"messages":[{"author":"Alice","text":"We should move payments to MongoDB."}]}'
# -> {"decision":"CONFLICT", "explanation":"... contradicts Use PostgreSQL ..."}
```

Full details: [`contextkeeper/README.md`](contextkeeper/README.md)

