Target architecture
┌──────────────────┐
│ Slack Export / │
│ Test Messages │
└────────┬─────────┘
│
▼
┌──────────────────┐
│ Conversation │
│ Buffer │
└────────┬─────────┘
│
idle / complexity
│
▼
┌──────────────────┐
│ Context Analyzer │
│ LLM │
└────────┬─────────┘
│
▼
┌──────────────────┐
│ Memory Evaluator│
│ │
│ Worth storing? │
│ Confidence │
│ Status │
└────────┬─────────┘
│
▼
┌────────────────────┐
│ Cognee │
│ graph + provenance│
└─────────┬──────────┘
│
▼
┌────────────────────┐
│ Qdrant │
│ semantic retrieval │
└─────────┬──────────┘
│
▼
┌────────────────────┐
│ Memory Reconciler │
│ │
│ NEW │
│ CONFIRM │
│ UPDATE │
│ CONFLICT │
│ CONTESTED │
└─────────┬──────────┘
│
▼
Memory Store
│
▼
Slack Bot
"conflict found"
Phase 0 — Freeze the MVP
Time: 0–5 min

Do not code yet.

Define the exact MVP:

Input

A conversation:

Alice: Should we use MongoDB for payments?
Bob: Maybe, it could scale better.
Sarah: But we need strong transactions.
Mike: PostgreSQL handles that better.
Alice: You're right, let's stay with PostgreSQL.
Output
{
"topic": "payment database",
"claim": "Use PostgreSQL",
"status": "ACTIVE",
"confidence": 89,
"agreement": 90,
"evidence": 4,
"recency": 100,
"source_reliability": 90
}

Then:

Existing memory:
PostgreSQL → Payments

New conversation:
MongoDB → Payments

        ↓

Qdrant retrieves PostgreSQL memory

        ↓

CONFLICT

That's the entire MVP.

Phase 1 — Project skeleton
Time: 5–10 min

Create:

contextkeeper/
│
├── app/
│ ├── main.py
│ ├── config.py
│ │
│ ├── models.py
│ │
│ ├── conversation.py
│ ├── analyzer.py
│ ├── scoring.py
│ ├── reconciler.py
│ │
│ ├── cognee_client.py
│ ├── qdrant_client.py
│ │
│ └── slack_bot.py # later
│
├── tests/
│ ├── test_scoring.py
│ ├── test_conversation.py
│ └── test_reconciler.py
│
├── scripts/
│ └── smoke_test.py
│
├── data/
│ └── demo_conversations.json
│
├── .env
├── requirements.txt
└── README.md

Use:

Python
FastAPI
Pydantic
Qdrant client
Cognee
LLM SDK
pytest
Phase 2 — Define the data model
Time: 10–18 min

Before touching Cognee/Qdrant, define your internal objects.

Message
class Message:
id: str
thread_id: str
channel: str
author: str
text: str
timestamp: datetime
Conversation
class Conversation:
thread_id: str
messages: list[Message]
started_at: datetime
last_message_at: datetime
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

Phase 3 — Implement confidence calculation
Time: 18–28 min

Do this before the external integrations.

confidence = (
0.40 _ agreement +
0.25 _ evidence +
0.20 _ recency +
0.15 _ source_reliability
)

All values are 0–100.

Example:

Agreement 94
Evidence 85
Recency 80
Source reliability 95

Result:

Confidence = 89.1

Round to:

89%
Implement tests immediately
test_high_confidence()
test_low_agreement_reduces_confidence()
test_old_memory_reduces_confidence()
test_confidence_is_0_to_100()
✅ CHECKPOINT 1

Run:

pytest tests/test_scoring.py

Do not continue until this passes.

Phase 4 — Conversation analyzer
Time: 28–40 min

Implement:

analyze_conversation(conversation)

The LLM should return structured JSON, not prose.

Example:

{
"topic": "Payment database",
"claims": [
{
"claim": "Use PostgreSQL",
"supporters": ["Alice", "Mike"],
"opponents": ["Bob"]
}
],
"decision": "Use PostgreSQL",
"status": "ACTIVE",
"reason": "Transaction requirements",
"worth_remembering": true
}

Also support:

PROVISIONAL
CONTESTED
ACTIVE
DISCARDED
Important

The LLM extracts:

topic
claim
participants
agreement
evidence
status
reason

Your Python code calculates:

confidence
final state transitions
thresholds

Don't let the LLM invent:

"confidence": 94

Phase 5 — Conversation trigger logic
Time: 40–47 min

Implement a simple buffer.

buffer.add(message)

Trigger analysis when:

idle_seconds >= 180

OR:

message_count >= 10

OR:

explicit_decision_detected(message)

OR:

contradiction_signals >= threshold

For the MVP, don't build a sophisticated scheduler.

A simple function is enough:

should_analyze(conversation) -> bool
Test
3 minutes idle → TRUE
9 messages → FALSE
10 messages → TRUE
"final decision" → TRUE
✅ CHECKPOINT 2

Run:

pytest tests/test_conversation.py

Then run the analyzer against:

demo_conversations.json

Verify that:

resolved conversation → ACTIVE
unresolved conversation → CONTESTED
irrelevant conversation → DISCARDED

Do not continue until this works.

Phase 6 — Qdrant first
Time: 47–60 min

I'd actually integrate Qdrant before Cognee because it is a very simple, visible retrieval dependency.

Qdrant's official Python quickstart uses qdrant-client, collections, point upserts, and query_points() for similarity retrieval.

Start Qdrant locally if possible:

docker run -p 6333:6333 qdrant/qdrant

The official quickstart exposes REST on port 6333 and provides the dashboard there as well.

Create:

collection: memories

Payload:

{
"memory_id": "mem_123",
"topic": "payment database",
"claim": "Use PostgreSQL",
"status": "ACTIVE",
"confidence": 89
}
Qdrant smoke test

Create one known memory:

"Payments use PostgreSQL because we require strong transactions."

Then query:

"Which database does the payment service use?"

Expected:

PostgreSQL memory
score > threshold

Qdrant supports attaching payload metadata to vectors and filtering retrieval by payload, which is useful later for status/channel/topic filtering.

✅ CHECKPOINT 3

Run:

python scripts/smoke_test.py qdrant

Expected:

[PASS] Qdrant connection
[PASS] Collection exists
[PASS] Memory inserted
[PASS] Semantic query
[PASS] PostgreSQL memory retrieved

Do not touch Cognee until this passes.

Phase 7 — Cognee integration
Time: 60–78 min

Now integrate Cognee.

Cognee's basic flow is:

add()
↓
cognify()
↓
search()/recall()

The official documentation describes add() as ingestion and cognify() as the process that turns the data into a knowledge graph; search then retrieves information from the processed graph.

For the MVP:

await cognee.add(
memory_text,
dataset_name="contextkeeper"
)

await cognee.cognify(
datasets=["contextkeeper"]
)

Then test retrieval.

Cognee's current documentation also exposes recall() as the high-level retrieval entry point, including retrieval modes such as chunks and graph-backed search.

What to put into Cognee

Don't just insert:

PostgreSQL

Insert the memory with context:

Decision:
The team decided to use PostgreSQL for the payment service.

Reason:
Strong transaction requirements.

Participants:
Alice, Bob, Sarah, Mike.

Status:
ACTIVE.

Source:
Slack #backend thread 182.

Original evidence:
...

This gives Cognee enough information to build useful relationships and provenance.

Cognee smoke test

Input:

The team decided to use PostgreSQL for payments.
They chose it because the payment system requires strong transaction support.
Alice, Bob and Sarah participated in the decision.

Query:

Why did the team choose PostgreSQL for payments?

Expected:

Strong transaction requirements.
✅ CHECKPOINT 4
[PASS] Cognee connection
[PASS] Data added
[PASS] Cognify completed
[PASS] Search completed
[PASS] Relevant relationship retrieved

Do not build reconciliation until this works.

Phase 8 — Memory Reconciliation
Time: 78–95 min

Now connect everything.

Core function:

async def process_conversation(conversation):

Flow:

Conversation
│
▼
LLM Analyzer
│
▼
Worth remembering?
│
NO ──────→ discard
│
YES
▼
Create candidate memory
│
▼
Qdrant search
│
▼
Existing related memories?
│
├── NO → NEW
│
▼
Compare candidate vs existing
│
├── CONFIRM
├── UPDATE
├── CONFLICT
└── CONTESTED 9. Reconciliation rules

Keep them simple.

NEW
No related memory above similarity threshold.

→ Create memory.

CONFIRM
Same claim

- new supporting evidence

→ Increase evidence/agreement.

CONTESTED
Conversation itself has conflicting positions.

→ Don't promote to ACTIVE.

CONFLICT
New ACTIVE/strong claim
contradicts
existing ACTIVE memory.

→ Alert later.

UPDATE
Conversation explicitly confirms
that old decision has changed.

→ Old memory becomes SUPERSEDED.

10. Confidence update

When new evidence arrives:

old memory
↓
retrieve
↓
merge evidence
↓
recalculate agreement
↓
recalculate recency
↓
recalculate reliability
↓
new confidence

Don't simply do:

92 + 5 = 97

Recalculate the formula from the underlying signals.

Phase 9 — End-to-End Backend Smoke Test
Time: 95–105 min

Before touching Slack, make the entire backend work from a CLI.

Create:

python scripts/demo.py

Input:

Conversation A:
"We've decided to use PostgreSQL for payments..."

Conversation B:
"Should we move payments to MongoDB?"

Conversation C:
"We've decided to move payments to MongoDB."

Expected:

Conversation A
→ NEW
→ PostgreSQL
→ ACTIVE
→ confidence 89%

Conversation B
→ CONTESTED / PROVISIONAL
→ no automatic overwrite

Conversation C
→ existing PostgreSQL retrieved
→ CONFLICT
→ requires confirmation

Output:

==================================
ContextKeeper Backend Smoke Test
==================================

[PASS] Conversation analysis
[PASS] Memory-worthiness
[PASS] Confidence calculation
[PASS] Cognee ingestion
[PASS] Qdrant retrieval
[PASS] Existing memory detection
[PASS] Conflict detection
[PASS] Memory state transition

RESULT: 7/7 PASS
🚨 Critical checkpoint

At this point you should have a working product without Slack.

If Slack integration completely fails, you still have something demonstrable.

Phase 10 — Memory persistence
Time: 105–110 min

Add simple SQLite/PostgreSQL persistence.

For MVP:

memories
────────────────────────
id
topic
claim
reason
status
confidence
agreement
evidence
recency
source_reliability
created_at
updated_at

And:

memory_evidence
────────────────────────
memory_id
message_id
thread_id
author
text
timestamp

The evidence table is valuable because your demo can show:

Why do you believe this?

Phase 11 — Slack Bot
Time: 110–120 min

Only now build Slack.

You don't need Slack to contain your intelligence.

Slack is simply:

INPUT
Slack message
↓
Backend

and:

OUTPUT
Backend
↓
Slack message

Slack's Bolt for Python supports message/event listeners, and Slack recommends Socket Mode as a convenient development setup that doesn't require exposing a public HTTP endpoint.

For sending messages, Bolt provides say() inside a listener, while client.chat_postMessage can be used directly for more advanced cases.

Minimal Slack implementation

Don't implement buttons initially.

Just:

@app.event("message")
def handle_message(event):
backend.ingest(...)

Then when the backend returns:

if result.status == "CONFLICT":
client.chat_postMessage(
channel=result.channel,
thread_ts=result.thread_ts,
text=build_conflict_message(result)
)

That's enough.

Final Slack demo
User:

"We've decided to switch payments to MongoDB."

Bot:

⚠️ Potential conflict with organizational memory

Existing memory:
Payments → PostgreSQL

Confidence: 89%

Evidence: 7 messages

Reason:
Strong transaction requirements

Your conversation suggests:
Payments → MongoDB

Please review before changing organizational memory.

That's all the Slack bot needs to do for MVP.

Complete 2-Hour Schedule
Time Task Result
0–5 Freeze MVP Exact scope
5–10 Project skeleton Runnable backend
10–18 Data models Typed objects
18–28 Confidence scoring Tested formula
28–40 LLM analyzer Structured conversation output
40–47 Conversation triggers Buffer + analysis rules
47–60 Qdrant Retrieval working
60–78 Cognee Knowledge graph working
78–95 Reconciliation New/confirm/conflict/contested
95–105 E2E smoke test Backend proven
105–110 Persistence Memory survives restart
110–120 Slack bot Live demo
The implementation dependency chain

This is the part I'd actually put on a second monitor during the hackathon:

                    ┌─────────────┐
                    │ DATA MODELS │
                    └──────┬──────┘
                           │
                         TEST
                           │
                           ▼
                    ┌─────────────┐
                    │   SCORING   │
                    └──────┬──────┘
                           │
                         TEST
                           │
                           ▼
                    ┌─────────────┐
                    │  ANALYZER   │
                    └──────┬──────┘
                           │
                         TEST
                           │
                           ▼
                    ┌─────────────┐
                    │  QDRANT     │
                    └──────┬──────┘
                           │
                     SMOKE TEST
                           │
                           ▼
                    ┌─────────────┐
                    │   COGNEE    │
                    └──────┬──────┘
                           │
                     SMOKE TEST
                           │
                           ▼
                    ┌─────────────┐
                    │ RECONCILER  │
                    └──────┬──────┘
                           │
                     E2E TEST
                           │
                           ▼
                    ┌─────────────┐
                    │   PERSIST   │
                    └──────┬──────┘
                           │
                     SMOKE TEST
                           │
                           ▼
                    ┌─────────────┐
                    │ SLACK BOT   │
                    └─────────────┘

The golden rule

After every box, stop for 30–60 seconds and verify:

Does it work?
│
┌───┴───┐
│ │
YES NO
│ │
▼ ▼
Next Fix it now

Never build on an unverified integration.

In particular, don't start writing reconciliation logic while you're still unsure whether your Cognee/Qdrant setup works. Cognee's current workflow explicitly depends on successful ingestion and knowledge-graph processing before retrieval, while Qdrant requires a collection and indexed points before semantic querying.
