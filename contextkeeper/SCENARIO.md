# Demo Scenario — ContextKeeper

Fully deterministic. No LLM, no API keys needed for analysis — a keyword
heuristic does everything, so the demo is fast and reproducible every run.

## The pre-seeded memory (mock)

On backend startup, `data/historical_messages.json` is ingested into Qdrant.
The one that matters:

```
Topic:      payments database
Decision:   Use PostgreSQL
Reason:     strong transaction requirements
Status:     ACTIVE
Confidence: ~96%
```

Two distractors are also seeded (auth service → Go, dashboard → React) to show
retrieval picks the *relevant* memory, not just any memory.

## Run it

Terminal 1 — backend:
```fish
cd contextkeeper/backend
python3 -m uvicorn app.main:app --port 8000
```

Terminal 2 — bot (tracks #slac-king by default, no env needed):
```fish
cd contextkeeper
python3 slack/bot.py
```
Only run ONE bot instance — two split Slack's events between them.

## The live demo (in #slac-king)

1. **Trigger the conflict.** Type:
   > I think we should move payments to MongoDB

   The bot auto-replies:
   > ⚠️ **CONFLICT** — memory check
   > Current discussion (Use Mongodb) contradicts an existing decision
   > (Use Postgresql, 96.0% confidence).
   > **Existing decision:** Use Postgresql (96.0%, ACTIVE)

2. **Show it's not noise-triggered.** Type:
   > anyone going for lunch?

   → bot stays silent (worth_remembering = false).

3. **Show agreement, not just conflict.** Type:
   > let's stick with PostgreSQL for payments

   → CONFIRM, no warning (silent — it only speaks up on conflicts).

Note: identical conflicts are de-duplicated — post a neutral line to reset
before repeating step 1.

## The pitch

The bot never overwrites memory. It surfaces when a live discussion contradicts
a past organizational decision, with an explainable confidence score, and lets
humans decide. Qdrant does semantic retrieval; the reconciliation + confidence
+ conflict layer is the differentiator.
