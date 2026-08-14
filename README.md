# SlacKing

![SlacKing](image/Slacking_img.png)

**A memory consistency layer for teams.** It remembers decisions your team made — and when a new conversation contradicts one, it warns you with an explainable confidence score, before the mistake ships.

```
people just chat  →  SlacKing reads along automatically  →  semantic recall of past decisions
                  →  confidence scoring  →  conflict warning posted back in the thread
```

## It's automatic — no command, no skill, no trigger

You don't run anything. **SlacKing passively watches the channel** and checks every message against your team's memory *as the conversation happens*. There's no `@mention`, no button, no "skill" to activate, no workflow to invoke — the moment someone proposes something that contradicts a past decision, the warning just appears in the thread.

- **Ambient, not on-demand** — it listens on Slack's `message` events; the check runs on its own for each new message.
- **Silent until it matters** — it stays quiet on small talk, agreement, and unrelated topics; it only speaks up on a real `CONFLICT`, `SUPERSEDE`, or a `CONTESTED` debate over something already decided.
- **Zero user friction** — nobody has to remember the tool exists. (A manual `/check-memory` command also exists, but it's a convenience, not the main path.)

## The problem

Teams re-decide the same thing twice, silently. "We use Postgres" gets said in March; someone proposes MongoDB in June and nobody remembers the first conversation. SlacKing catches that moment — automatically, without anyone asking it to.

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

## Requirements

- **Python 3.9+**
- Python packages (installed below) — pinned in `contextkeeper/backend/requirements.txt`:
  `fastapi`, `uvicorn`, `qdrant-client[fastembed]`, `slack_bolt`, `slack_sdk`, `httpx`, `pydantic`, `pytest`. Optional: `cognee`, `anthropic` (only if you enable the LLM/graph).
- **No API keys required** to run, test, or demo — it falls back to a deterministic analyzer + in-memory Qdrant + SQLite.
- **Only for the live Slack bot:** a Socket-Mode Slack app with `SLACK_BOT_TOKEN` + `SLACK_APP_TOKEN` (see [Slack setup](#run-the-live-slack-bot-optional)).

## Install

```bash
cd contextkeeper/backend
pip install -r requirements.txt
```

First run downloads a small local embedding model (~15s, one time).

## Verify (no keys, offline)

```bash
cd contextkeeper/backend
python -m pytest                 # 16/16 unit tests
python scripts/smoke_test.py     # full pipeline, 6/6 PASS
```

## Run the API

```bash
cd contextkeeper/backend
python3 -m uvicorn app.main:app --port 8000
# wait for: Application startup complete.

curl -X POST localhost:8000/api/check-memory -H 'content-type: application/json' \
  -d '{"messages":[{"author":"Alice","text":"We should move payments to MongoDB."}]}'
# -> {"decision":"CONFLICT", "explanation":"... contradicts Use PostgreSQL ..."}
```

## Run the live Slack bot (optional)

Needs a Socket-Mode Slack app. Put the tokens in a `.env` at the repo root
(see `.env.example`):

```
SLACK_BOT_TOKEN=xoxb-...
SLACK_APP_TOKEN=xapp-...
```

Slack app config: enable **Socket Mode** and **Event Subscriptions**, subscribe
the bot to the `message.channels` event, add scopes `channels:history` +
`chat:write`, add a `/check-memory` slash command, then invite the bot to your
channel (`/invite @slacking`).

Start **backend first, then the bot** — in two terminals, **one bot instance only**
(two instances split Slack's events between them):

```bash
# terminal 1 — backend
cd contextkeeper/backend && python3 -m uvicorn app.main:app --port 8000

# terminal 2 — bot (tracks #slac-king by default; override with TRACK_CHANNEL=<id>)
cd contextkeeper && python3 slack/bot.py
```

Then post in the channel — the bot warns on a conflict with an existing decision.

Full walkthrough: [`contextkeeper/SCENARIO.md`](contextkeeper/SCENARIO.md) ·
More detail: [`contextkeeper/README.md`](contextkeeper/README.md)

