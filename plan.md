Hackathon Plan — ContextKeeper
🎯 Core idea

Build a self-maintaining organizational memory for Slack.

Instead of storing every Slack message, the system decides what is worth remembering, creates structured memories, and continuously checks new conversations against existing knowledge.

When it detects a potential contradiction, it alerts the user directly in Slack.

🧠 Main flow
SLACK
│
▼
┌─────────────────┐
│ Ingestion Layer │
│ │
│ messages │
│ threads │
└────────┬────────┘
▼
┌─────────────────┐
│ Memory Evaluator│
│ │
│ Worth keeping? │
└────────┬────────┘
│
┌─────┴─────┐
│ │
NO YES
│ │
discard ▼
┌─────────────────┐
│ Cognee │
│ │
│ structure │
│ entities │
│ relationships │
│ provenance │
└────────┬────────┘
▼
┌─────────────────┐
│ Qdrant │
│ │
│ retrieve related│
│ memories │
└────────┬────────┘
▼
┌─────────────────┐
│ Conflict / │
│ Change Detector │
└────────┬────────┘
│
┌─────┴─────┐
│ │
Compatible Conflict
│ │
▼ ▼
Update memory 🚨 Slack
notification

1. Ingest Slack

Your wrapper receives:

messages
threads
author
channel
timestamp
thread ID

Initially, use the provided sample Slack dataset/export rather than spending too much time building a live Slack integration.

2. Decide what is worth remembering

Don't save every message.

Classify messages as:

DISCUSSION
QUESTION
DECISION
FACT
POLICY
PROCESS
INCIDENT
UPDATE

For example:

“Maybe PostgreSQL would work.”

→ probably discussion, low memory value.

But:

“We've decided to use PostgreSQL for the payment service.”

→ decision, high memory value.

3. Create a structured memory

For important information, create something like:

┌──────────────────────────────────┐
│ MEMORY #142 │
├──────────────────────────────────┤
│ Topic: Payments Database │
│ │
│ Decision: Use PostgreSQL │
│ │
│ Reason: │
│ Strong transaction requirements │
│ │
│ Confidence: 92% │
│ Evidence: 7 messages │
│ Agreement: 94% │
│ Recency: 85% │
│ Status: ACTIVE │
│ │
│ Participants: 5 │
│ Last confirmed: Apr 12 │
│ │
│ Related: │
│ → Payment architecture │
│ → SQLAlchemy │
│ │
│ Sources: │
│ → #backend / thread 182 │
└──────────────────────────────────┘

This is the organizational memory.

4. Use Cognee for the memory structure

Cognee's role:

Turn messy Slack conversations into connected knowledge.

You want relationships such as:

PostgreSQL
│
├── used by → Payment Service
├── chosen because → Transactions
├── discussed by → Alice
├── related to → SQLAlchemy
└── source → Slack thread 5. Use Qdrant to find existing knowledge

When a new message arrives:

“We should move payments to MongoDB.”

Qdrant searches for semantically related memories.

It should find:

Memory #142
PostgreSQL
Payment service
Database architecture

even if the new message doesn't use exactly the same terminology.

6. Detect conflicts

Compare the new information with existing memory.

Existing:

PostgreSQL
Status: ACTIVE
Confidence: 92%

        VS

New:

MongoDB
Status: PROPOSED

Your system determines:

⚠️ POTENTIAL CONFLICT

But importantly, distinguish between:

“Should we consider MongoDB?”

and:

“We've decided to move to MongoDB.”

Only the second should potentially change organizational memory.

7. Alert the user in Slack

The bot posts something like:

⚠️ Potential conflict with organizational memory

I found an existing decision to use PostgreSQL for the payment service.

Reason: Strong transaction requirements
Confidence: 92%
Evidence: 7 messages
Last confirmed: Apr 12

Your message proposes MongoDB.

Is this a new decision?

[Update Memory] [Keep Existing] [Review Evidence]

This is your wow moment.

8. Preserve history

Don't overwrite old knowledge.

If the team confirms MongoDB:

April
PostgreSQL
ACTIVE

        ↓

August
MongoDB proposed

        ↓

August
MongoDB confirmed

        ↓

PostgreSQL
SUPERSEDED

The system now knows what changed and why.

That's important because organizational memory isn't just:

“What do we believe now?”

It's also:

“How did we get here?”

🏆 Your 2-minute demo
0:00–0:20

Show the existing memory:

“Our team decided to use PostgreSQL for payments.”

0:20–0:40

Someone posts in Slack:

“Let's move the payment service to MongoDB.”

0:40–1:10

Your system:

Cognee → understands the message

Qdrant → finds the existing PostgreSQL memory

Conflict detector → identifies contradiction

1:10–1:30

Bot posts the warning in Slack with:

old decision
reason
confidence
evidence
original messages
1:30–1:50

User confirms:

“Yes, we're changing the decision.”

Memory changes:

PostgreSQL → SUPERSEDED
MongoDB → ACTIVE

while preserving the history.

1:50–2:00

Finish with:

“We don't just give agents memory. We give organizations memory that can notice when its knowledge changes.”

🛠️ MVP priority

If time gets tight, build in this order:

Slack/sample data ingestion
Memory classification
Cognee integration
Qdrant retrieval
Conflict detection
Slack notification
Beautiful memory visualization

Don't start with the UI.

The conflict detection loop is the actual product.

The whole project in one sentence

ContextKeeper continuously turns Slack conversations into structured organizational memory, checks new information against what the organization already knows, and alerts people when decisions or knowledge conflict.
