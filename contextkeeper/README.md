# ContextKeeper

A **memory consistency layer for teams**. It remembers organizational decisions,
and when a new discussion contradicts one, it warns the team — with an explainable
confidence score. It never silently overwrites memory; humans decide.

```
Past decision → persistent memory → new conversation → semantic retrieval
             → conflict detection → explainable confidence → human warning
```

- **Cognee** — structured/persistent memory layer (optional; SQLite fallback)
- **Qdrant** — semantic retrieval (in-memory + local fastembed, no server needed)
- **Our layer** — reconciliation + confidence + conflict detection (the differentiator)
- **Slack** — where the warning shows up (`/check-memory`)

## Run it (offline, no keys)

```bash
cd backend
pip install -r requirements.txt
python -m pytest                 # unit tests
python scripts/smoke_test.py     # full pipeline, 6/6 PASS
python scripts/ingest_demo.py    # see what gets remembered
```

Start the API:

```bash
cd backend && uvicorn app.main:app --reload
curl -X POST localhost:8000/api/check-memory -H 'content-type: application/json' \
  -d '{"messages":[{"author":"Alice","text":"We should move payments to MongoDB."}]}'
# -> {"decision":"CONFLICT", "explanation":"... contradicts Use PostgreSQL ..."}
```

## Slack (needs tokens)

Create a Socket-Mode app with a `/check-memory` slash command and
`channels:history` scope, then:

```bash
cp .env.example .env   # fill SLACK_BOT_TOKEN + SLACK_APP_TOKEN
python slack/bot.py
```

In Slack: chat, then run `/check-memory` — the bot analyzes the recent messages
and posts the reconciliation result.

## How confidence works

Deterministic, not LLM-decided. The LLM (or offline heuristic) supplies signals;
Python computes the score:

```
confidence = 0.40·agreement + 0.25·evidence + 0.20·recency + 0.15·source_reliability
```

## Reconciliation outcomes

`NEW` · `CONFIRM` · `CONTESTED` · `CONFLICT` · `SUPERSEDE` (flagged for a human).

## Deliberately out of MVP scope

Automatic message monitoring, idle detection, auto-updating/superseding memory,
dashboard, auth. `/check-memory` is the explicit trigger — reliable to demo.
Offline by default: no LLM key → keyword heuristic analyzer; no Cognee → SQLite +
Qdrant. Set `ANTHROPIC_API_KEY` for the real LLM analyzer.
