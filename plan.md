Hackathon Plan — ContextKeeper
A self-maintaining organizational memory for Slack

ContextKeeper doesn't treat every Slack message as truth. It observes conversations, decides what is worth remembering, detects contradictions and uncertainty, and maintains an evolving memory of organizational knowledge.

1. Core Problem

Slack contains valuable organizational knowledge, but most of it is:

temporary discussion
speculation
questions
outdated decisions
contradictory information
repeated conversations

A traditional RAG system might retrieve all of these and present them as equally trustworthy.

ContextKeeper instead tries to answer:

“What does the organization actually know, how confident are we about it, and has that knowledge changed?”

2. Main Architecture
   SLACK
   │
   ▼
   ┌─────────────────┐
   │ Slack Ingestion │
   └────────┬────────┘
   │
   ▼
   ┌─────────────────┐
   │ Conversation │
   │ Buffer │
   │ │
   │ messages/thread │
   └────────┬────────┘
   │
   ┌────────────┴────────────┐
   │ │
   Idle 3–5 min Conversation
   │ getting complex
   │ │
   └────────────┬────────────┘
   ▼
   ┌────────────────────┐
   │ Context Analyzer │
   │ │
   │ Topic │
   │ Intent │
   │ Claims │
   │ Decision │
   │ Consensus │
   └──────────┬─────────┘
   ▼
   ┌────────────────────┐
   │ Memory Evaluator │
   │ │
   │ Worth remembering? │
   │ Evidence? │
   │ Agreement? │
   │ Recency? │
   └──────────┬─────────┘
   │
   ▼
   ┌───────────────┐
   │ Cognee │
   │ │
   │ Knowledge + │
   │ relationships │
   │ provenance │
   └───────┬───────┘
   │
   ▼
   ┌───────────────┐
   │ Qdrant │
   │ │
   │ Related │
   │ memories │
   └───────┬───────┘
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
   └──────────┬─────────┘
   │
   ┌──────────┼──────────┐
   ▼ ▼ ▼
   Memory Update Slack
   store history alert
3. Slack Ingestion

Build a small backend that receives Slack messages/threads.

Each message contains:

message_id
thread_id
channel
author
timestamp
text

For the hackathon, start with the provided Slack export/sample dataset. Add live Slack events if time permits.

4. Conversation Buffer

Don't evaluate every message independently.

Group messages into conversations/threads:

Alice: Should we use MongoDB?
Bob: Maybe.
Sarah: What about transactions?
Mike: I don't think it's suitable.
Alice: Maybe PostgreSQL is better.

The system temporarily buffers the conversation so the LLM can understand the context and outcome, rather than interpreting one message in isolation.

5. When should a conversation be analyzed?

Don't rely only on an idle timeout.

Use multiple triggers.

Trigger A — Inactivity

If no new messages arrive for 3–5 minutes:

Conversation idle
↓
Analyze
Trigger B — Conversation becomes complex

For example:

10+ messages
3+ participants
multiple competing entities
multiple questions
contradictory claims

→ Analyze even though people are still talking.

Trigger C — Explicit decision language

Examples:

“We've decided…”

“Final decision…”

“Let's go with…”

→ Analyze immediately.

This prevents the system from waiting forever for conversations that spiral without resolution.

6. Context Analyzer

Send the conversation context to an LLM.

The LLM extracts structured information:

{
"topic": "Payment database",
"claims": [
"MongoDB was proposed",
"PostgreSQL was proposed"
],
"decision": null,
"consensus": "low",
"status": "contested",
"reason": "Transaction requirements",
"worth_remembering": true
}

The LLM extracts information.

It should not be responsible for calculating the final confidence score.

Your backend calculates that deterministically.

7. Memory Classification

Every conversation gets classified into something like:

DISCUSSION
QUESTION
FACT
DECISION
POLICY
PROCESS
INCIDENT
UPDATE

Then decide whether it deserves long-term memory.

For example:

Low value

“Maybe Redis would be useful?”

Memory worth keeping: NO
High value

“We've decided to use Redis for caching.”

Memory worth keeping: YES 8. Memory States

Don't just use stored/not stored.

Use:

⚪ DISCARDED

Not useful enough to remember.

🟡 PROVISIONAL

Potentially useful, but not sufficiently confirmed.

🔴 CONTESTED

Conflicting information exists or the discussion is unresolved.

🟢 ACTIVE

Reliable current organizational knowledge.

⚫ SUPERSEDED

Previously active knowledge that has been replaced.

Example:

PostgreSQL
│
▼
ACTIVE
│
│ new discussion
▼
CONTESTED
│
│ confirmed change
▼
SUPERSEDED

MongoDB
│
▼
ACTIVE 9. Confidence Score

Every memory gets a Memory Confidence score from 0–100.

The score is calculated by your backend:

Confidence =
0.40 × Agreement

- 0.25 × Evidence
- 0.20 × Recency
- 0.15 × Source Reliability

The important thing is that each component is explainable.

Agreement — 40%

How much do relevant participants agree?

Simple MVP:

Agreement =
supporting participants
──────────────────────── × 100
relevant participants

Example:

5 support
1 neutral
1 disagree

Agreement ≈ 71%

Important: multiple messages from the same person should not count as multiple independent votes.

Evidence — 25%

How much supporting evidence exists?

Example:

1 supporting message → ~30
3 messages → ~60
5 messages → ~80
10+ messages → 100

Use diminishing returns so that 100 repeated messages don't automatically mean something is true.

Recency — 20%

Recent knowledge gets a higher score.

Example MVP:

< 7 days → 100
< 30 days → 90
< 90 days → 75
< 180 days → 60
< 1 year → 40

> 1 year → 20

Later, make the decay depend on the type of information.

Source Reliability — 15%

Evaluate the quality of the source, not simply someone's job title.

Signals can include:

explicit decision language
confirmation by multiple people
appropriate channel
repeated later references
evidence from actual processes/systems

For example:

"We should probably use PostgreSQL."
→ low

"Decision: we're using PostgreSQL."
→ higher

"Decision confirmed. Payments will use PostgreSQL."

- multiple confirmations
  → very high

10. Confidence ≠ Agreement

Keep these separate.

Agreement

How much do people in the conversation agree?

Confidence

How confident are we that this represents reliable organizational knowledge?

Example:

Everyone agrees:

"Let's deploy Friday."

Agreement = 100%

But:
casual discussion
no evidence
no formal decision

Confidence = 45%

Another:

3 people agree:

"Payments use PostgreSQL."

But:
5 supporting threads
explicit decision
referenced for months
no contradiction

Agreement = 80%

Confidence = 94%

This distinction should be part of your pitch.

11. Confidence changes over time

Confidence is not permanent.

Example:

PostgreSQL
Confidence: 92%
Status: ACTIVE

A contradictory proposal appears:

PostgreSQL
92% → 72%
Status: CONTESTED

More evidence supports MongoDB:

PostgreSQL
72% → 55%

MongoDB
30% → 68%

After human confirmation:

MongoDB
89%
ACTIVE

PostgreSQL
41%
SUPERSEDED

This gives your system evolving memory rather than static RAG documents.

12. Cognee's Role

Cognee is responsible for turning the conversation into connected organizational knowledge.

Example:

PostgreSQL
│
├── used by → Payment Service
├── chosen because → Transactions
├── discussed by → Alice
├── related to → Payment Architecture
└── source → Slack thread #182

It gives you the memory/knowledge structure and provenance.

13. Qdrant's Role

When new information arrives:

“We're moving payments to MongoDB.”

Qdrant finds semantically related existing memories:

Memory #142
PostgreSQL
Payment Service
Database Architecture

Your application then compares the new information against those memories.

So:

Qdrant answers:

“What do we already know that's relevant?”

Your application answers:

“Does this conflict with what we know?”

14. Memory Reconciliation

Your backend compares the new context with retrieved memories.

Possible outcomes:

NEW

No related memory exists.

→ Create memory.

CONFIRM

New conversation supports existing knowledge.

Confidence: 92% → 96%
Evidence: 7 → 11
UPDATE

Existing knowledge has changed.

→ Create a new version.

CONFLICT

New information contradicts active memory.

→ Alert the user.

CONTESTED

The conversation itself hasn't reached a conclusion.

→ Don't promote it to active organizational knowledge.

15. Conflict Detection Example

Existing memory:

┌──────────────────────────────┐
│ Payments Database │
│ │
│ PostgreSQL │
│ │
│ Status: ACTIVE │
│ Confidence: 92% │
│ Evidence: 7 messages │
│ Last confirmed: Apr 12 │
└──────────────────────────────┘

New Slack conversation:

“We should move payments to MongoDB.”

Qdrant retrieves the PostgreSQL memory.

The reconciler detects:

Existing: PostgreSQL
New: MongoDB

Relationship: CONFLICT 16. Slack Alert

The bot replies:

⚠️ Potential conflict with organizational memory

I found an active decision to use PostgreSQL for Payments.

Reason: Strong transaction requirements
Confidence: 92%
Evidence: 7 messages
Last confirmed: Apr 12

This conversation proposes MongoDB.

What should happen?

[Update Memory] [Keep Existing] [Review Evidence]

Human confirmation is important.

The AI should not silently rewrite organizational knowledge.

17. Unresolved Conversation

If the conversation looks like:

Alice: MongoDB?
Bob: Sounds good.
Sarah: What about transactions?
Mike: I don't think it's suitable.
Alice: Maybe PostgreSQL.
Bob: Not sure.

The system should not conclude:

Decision = MongoDB

Instead:

┌──────────────────────────────┐
│ ⚠️ CONTESTED MEMORY │
├──────────────────────────────┤
│ Topic: Payment Database │
│ │
│ MongoDB │
│ PostgreSQL │
│ │
│ Status: CONTESTED │
│ Confidence: 34% │
│ │
│ Reason: │
│ No clear consensus. │
│ Transaction requirements │
│ remain unresolved. │
└──────────────────────────────┘

The bot could tell the team:

“I haven't recorded a new decision because this conversation appears unresolved.”

This is one of the strongest features of the project.

18. Memory Object

Your final memory representation:

┌─────────────────────────────────────┐
│ MEMORY #142 │
├─────────────────────────────────────┤
│ Topic │
│ Payments Database │
│ │
│ Decision │
│ Use PostgreSQL │
│ │
│ Reason │
│ Strong transaction requirements │
│ │
│ Status │
│ 🟢 ACTIVE │
│ │
│ Confidence │
│ 89% │
│ │
│ ───── Confidence Breakdown ───── │
│ Agreement 94% │
│ Evidence 85% │
│ Recency 80% │
│ Source Reliability 95% │
│ │
│ Evidence │
│ 7 messages / 3 threads │
│ │
│ Participants │
│ 5 │
│ │
│ Last confirmed │
│ Apr 12 │
│ │
│ Sources │
│ #backend / thread 182 │
│ │
│ Related memories │
│ Payment architecture │
│ Transaction requirements │
└─────────────────────────────────────┘ 19. Backend

You only need a relatively small backend:

Python
│
├── FastAPI
│
├── Slack event handler
│
├── Conversation buffer
│
├── Context analyzer
│
├── Memory evaluator
│
├── Confidence calculator
│
├── Conflict detector
│
├── Cognee integration
│
├── Qdrant integration
│
└── Memory state/database

Use SQLite/PostgreSQL for application state.

Qdrant

Semantic retrieval

Cognee

Connected organizational memory

Your database

Memory state, versions and application data

LLM

Conversation understanding and extraction

Your Python code

Scoring, rules and reconciliation

20. Optimize LLM usage

Don't call the LLM for every Slack message.

Instead:

100 Slack messages
│
▼
Cheap ingestion/filtering
│
▼
10 conversation groups
│
▼
3 interesting conversations
│
▼
3 LLM analyses
│
▼
2 memory updates

The conversation buffer is therefore both:

a context mechanism and a cost/latency optimization.
