MVP Implementation Plan — 2 Hours

Global rule:
check and verify each step before impelementing N + 1 step.
Commit each step and push
Crete a smoke test and run run for verification

1. Final MVP
   What the system does

You will pre-ingest historical Slack conversations into Cognee/Qdrant.

Then, during the live demo:

Alice: We should move payments to MongoDB.

Bob: Yeah, I agree.

         ↓

/check-memory

         ↓

Memory Agent

         ↓

Qdrant finds:

"Payments → PostgreSQL"

         ↓

Reconciliation

         ↓

⚠️ CONFLICT

         ↓

Slack response

The bot does not automatically change the existing memory.

It tells the team:

"Your current discussion appears to contradict an existing organizational decision."

2. Architecture
   HISTORICAL DATA
   │
   ▼
   ┌─────────────────┐
   │ Memory Ingestion│
   └────────┬────────┘
   │
   ▼
   ┌─────────┐
   │ Cognee │
   │ │
   │ Graph + │
   │ Context │
   └────┬────┘
   │
   ▼
   ┌─────────┐
   │ Qdrant │
   │ │
   │Retrieval│
   └────┬────┘
   │
   │
   ┌───────────────┴────────────────┐
   │ │
   ▼ │
   LIVE SLACK │
   │ │
   │ /check-memory │
   ▼ │
   ┌───────────────┐ │
   │ Python API │◄───────────────────────┘
   │ │
   │ Analyze │
   │ Score │
   │ Reconcile │
   └───────┬───────┘
   │
   ▼
   ┌──────────────────┐
   │ Conflict Result │
   └────────┬─────────┘
   │
   ▼
   Slack
3. Technology Choice
   Component Technology
   Backend Python
   API FastAPI
   LLM Hackathon-provided/API model
   Memory/knowledge graph Cognee
   Vector retrieval Qdrant
   Persistence SQLite for MVP
   Slack Bolt for Python
   Slack connection Socket Mode
   Tests pytest
   Explicitly NOT using

For this MVP:

❌ Slack CLI
❌ Deno
❌ Slack Workflow Apps
❌ Slack triggers
❌ automatic idle detection
❌ background conversation workers
❌ frontend
❌ production deployment

The Slack layer is intentionally tiny.

4. Project Structure
   contextkeeper/
   │
   ├── backend/
   │ ├── app/
   │ │ ├── main.py
   │ │ ├── models.py
   │ │ ├── analyzer.py
   │ │ ├── scoring.py
   │ │ ├── reconciler.py
   │ │ ├── conversation.py
   │ │ ├── memory.py
   │ │ ├── cognee_client.py
   │ │ └── qdrant_client.py
   │ │
   │ ├── tests/
   │ │ ├── test_scoring.py
   │ │ ├── test_analyzer.py
   │ │ └── test_reconciler.py
   │ │
   │ └── scripts/
   │ ├── ingest_demo.py
   │ └── smoke_test.py
   │
   ├── slack/
   │ └── bot.py
   │
   ├── data/
   │ └── historical_messages.json
   │
   ├── .env
   ├── requirements.txt
   └── README.md
   Phase 1 — Define the Memory Model
   0–10 minutes

Create the basic models first.

Message
class Message:
id: str
channel_id: str
thread_id: str
author: str
text: str
timestamp: datetime
Memory
class Memory:
id: str

    topic: str
    claim: str
    reason: str


    status: str


    confidence: float
    agreement: float
    evidence: float
    recency: float
    source_reliability: float


    participants: list[str]
    source_messages: list[str]


    created_at: datetime
    updated_at: datetime

Possible statuses:

ACTIVE
PROPOSED
CONTESTED
SUPERSEDED
DISCARDED
Verify

Create a simple test:

memory = Memory(...)
assert memory.status == "ACTIVE"
✅ Checkpoint 1
[PASS] Models import
[PASS] Memory creation
[PASS] Status validation

Do not continue if the models aren't working.

Phase 2 — Confidence Calculation
10–20 minutes

Implement:

Confidence =
0.40 × Agreement

- 0.25 × Evidence
- 0.20 × Recency
- 0.15 × Source Reliability

Example:

Agreement: 94
Evidence: 85
Recency: 90
Source reliability: 95

Result:

0.40×94 +
0.25×85 +
0.20×90 +
0.15×95

= 91.3

→ 91%

Keep the formula deterministic.

The LLM should not directly decide:

confidence = 92

The LLM provides the underlying signals.

Your Python code calculates the final score.

Tests
test_high_confidence()
test_low_agreement()
test_low_evidence()
test_old_memory()
test_score_range()
✅ Checkpoint 2
pytest tests/test_scoring.py

Expected:

5/5 PASS
Phase 3 — Conversation Analyzer
20–35 minutes

Create:

analyzer.py

Input:

{
"messages": [
{
"author": "Alice",
"text": "We should use MongoDB."
},
{
"author": "Bob",
"text": "I agree."
}
]
}

LLM output:

{
"topic": "payment database",
"claim": "Use MongoDB",
"reason": "Simpler document model",
"worth_remembering": true,
"agreement": 90,
"evidence": 70,
"participants": ["Alice", "Bob"],
"status": "PROPOSED"
}

The backend then calculates:

confidence = scoring(...)
Three mandatory analyzer tests
Test A — Decision
"We decided to use PostgreSQL."

→ worth_remembering = true
→ ACTIVE
Test B — Argument
"Maybe MongoDB?"
"Maybe PostgreSQL?"
"No idea yet."

→ worth_remembering = true
→ CONTESTED
Test C — Noise
"Anyone going for lunch?"

→ worth_remembering = false
→ DISCARDED
✅ Checkpoint 3

All three must pass.

Phase 4 — Historical Data
35–45 minutes

Create a small controlled dataset.

Don't waste time trying to import a real Slack workspace.

For the demo:

data/historical_messages.json

Use approximately 20–50 messages.

Example:

Alice:
We need to choose a database for payments.

Bob:
PostgreSQL makes sense because we need transactions.

Sarah:
Agreed.

Mike:
It also matches our existing infrastructure.

Alice:
Okay, let's use PostgreSQL.

Add some unrelated conversations:

Frontend:
Should we use React or Vue?

DevOps:
The deployment takes 5 minutes.

Marketing:
The launch is Friday.

This lets you demonstrate that the system can distinguish relevant memories.

Phase 5 — Cognee Ingestion
45–60 minutes

Build:

scripts/ingest_demo.py

Flow:

Historical messages
↓
Conversation grouping
↓
LLM analysis
↓
Memory candidates
↓
Worth remembering?
↓
Cognee

For each important conversation, create a rich memory document:

Decision:
Use PostgreSQL for payments.

Topic:
Payment database.

Reason:
Strong transaction requirements.

Participants:
Alice, Bob, Sarah, Mike.

Status:
ACTIVE.

Evidence:

<source messages>

Then send it through Cognee.

Conceptually:

await cognee.add(memory_text)
await cognee.cognify()
✅ Checkpoint 4

Verify that Cognee can retrieve something meaningful:

Question:

Why did the team choose PostgreSQL?

Expected:

Strong transaction requirements.

If this doesn't work, stop and fix it before proceeding.

Phase 6 — Qdrant Retrieval
60–72 minutes

Create the Qdrant collection:

memories

Store:

vector

- memory_id
- topic
- claim
- status
- confidence

Example payload:

{
"memory_id": "mem_001",
"topic": "payment database",
"claim": "Use PostgreSQL",
"status": "ACTIVE",
"confidence": 91
}

Test:

Query:

What database should we use for payments?

Expected:

Payment database → PostgreSQL
✅ Checkpoint 5

Smoke test:

[PASS] Qdrant connection
[PASS] Collection
[PASS] Insert
[PASS] Query
[PASS] Relevant memory

Do not continue until this works.

Phase 7 — Reconciliation Engine
72–87 minutes

This is the core of your project.

Implement:

reconcile(new_memory, existing_memories)
Rule 1 — NEW
No related memory found.

→ NEW
Rule 2 — CONFIRM
New claim agrees with existing memory.

→ CONFIRM

Example:

Existing:
PostgreSQL

New:
PostgreSQL

→ CONFIRM
Rule 3 — CONTESTED
Current conversation has disagreement
and no final decision.

→ CONTESTED
Rule 4 — CONFLICT
Existing:
PostgreSQL

New:
MongoDB

Same topic:
YES

Contradiction:
YES

Existing memory confidence:
HIGH

→ CONFLICT
Rule 5 — SUPERSEDE

For MVP, you can detect this but do not automatically perform it.

Example:

"We previously used PostgreSQL,
but today we officially decided to move to MongoDB."

→ SUPERSEDES PostgreSQL

For the demo, flag it for human confirmation.

Phase 8 — Full Backend Smoke Test
87–95 minutes

This is your most important test.

Run:

python scripts/smoke_test.py

It should execute the entire pipeline:

Conversation
↓
Analyzer
↓
Memory evaluation
↓
Confidence
↓
Cognee
↓
Qdrant
↓
Retrieval
↓
Reconciliation

Expected:

==================================
ContextKeeper Smoke Test
==================================

[PASS] Analyzer
[PASS] Worth remembering
[PASS] Confidence
[PASS] Cognee
[PASS] Qdrant
[PASS] Retrieval
[PASS] Conflict detection

7/7 PASS
🚨 Critical rule

Do not start Slack until this passes.

At this point, you already have a valid MVP.

Phase 9 — Minimal Slack Bot
95–110 minutes

Now create the smallest possible Slack interface.

Use Bolt for Python + Socket Mode rather than Slack CLI/Deno.

The bot only needs one action:

/check-memory

You don't need to process every Slack message.

Slack flow
User conversation
↓
/check-memory
↓
Bot retrieves recent channel messages
↓
POST /api/check-memory
↓
Python backend
↓
Analyzer
↓
Qdrant
↓
Reconciler
↓
Result
↓
Slack response
Phase 10 — Slack Smoke Test
110–115 minutes

First test something trivial.

In Slack:

/check-memory

Expected:

Memory check started...

Then test the actual backend.

✅ Checkpoint 6
[PASS] Bot connected
[PASS] Command received
[PASS] Channel identified
[PASS] Backend called
[PASS] Response posted
Phase 11 — Prepare the Demo
115–120 minutes

Don't spend the last five minutes coding.

Set up the Slack conversation.

Historical memory

Already exists:

┌──────────────────────────────────┐
│ Memory: "Use PostgreSQL" │
├──────────────────────────────────┤
│ Topic Payments │
│ Confidence 91% │
│ Evidence 7 messages │
│ Agreement 94% │
│ Recency 90% │
│ Status ACTIVE │
│ │
│ Reason │
│ Strong transaction requirements │
└──────────────────────────────────┘
Live conversation

You:

I think we should move payments to MongoDB.

Teammate:

Yeah, I agree. MongoDB might be easier.

Then:

/check-memory

Bot:

⚠️ Potential conflict with organizational memory

Existing decision: Payments → PostgreSQL

Confidence: 91%

Evidence: 7 messages

Reason: Strong transaction requirements

Current discussion: Payments → MongoDB

This appears to contradict an existing decision.

Final 2-Hour Timeline
Time Work Must pass
0–10 Models Models work
10–20 Confidence pytest
20–35 Analyzer 3 scenarios
35–45 Demo dataset Data ready
45–60 Cognee Retrieval works
60–72 Qdrant Retrieval smoke test
72–87 Reconciliation Conflict works
87–95 E2E backend Full smoke test
95–110 Slack Bolt /check-memory works
110–115 Slack smoke test End-to-end
115–120 Demo setup Stop coding
What You Are Deliberately Postponing

These are v2, not MVP:

❌ Slack CLI
❌ Deno
❌ Automatic message monitoring
❌ 3–5 minute idle detection
❌ Conversation segmentation
❌ Automatic memory updates
❌ Automatic decision superseding
❌ Dashboard
❌ Authentication
❌ Multi-user permissions
❌ Jira
❌ Notion
❌ Skill generation

If a judge asks:

"Why doesn't it automatically monitor every conversation?"

Your answer is:

"For the MVP, /check-memory is our explicit analysis trigger. This lets us demonstrate the memory reconciliation loop reliably. The next step would be automatic conversation-boundary detection and background analysis."

That's a completely reasonable MVP boundary.

Your actual differentiator

Don't pitch this as:

"We built a Slack bot using Cognee and Qdrant."

That's what many teams will probably do.

Pitch:

"We built a memory consistency layer for teams."

The interesting loop is:

Past decision
↓
Persistent organizational memory
↓
New conversation
↓
Semantic retrieval
↓
Conflict detection
↓
Explainable confidence
↓
Human warning

Cognee gives you the structured/persistent memory layer.

Qdrant gives you the retrieval layer.

Your innovation is the memory reconciliation + confidence + conflict detection layer.

Slack is simply where the team gets the warning.

That is the version I'd build with a hard 2-hour limit.
