# DecisionVault 🧠  
### Outcome-Aware Decision Memory Engine for Engineering Teams

DecisionVault is a backend-first system for capturing, embedding, auditing, and analyzing real engineering and architecture decisions.  
It turns past decisions into a **searchable, outcome-aware knowledge base** that improves how teams reason over time.

Unlike documentation tools or static decision logs, DecisionVault treats decisions as **first-class data**:
- Decisions are embedded
- Retrieved semantically
- Scored with historical outcomes
- Audited end-to-end
- Analyzed for long-term drift

This project reflects how modern engineering teams actually learn from prior decisions.

---

## Why DecisionVault?

Engineering teams make critical decisions continuously:
- Architecture and system design
- Tooling and platform trade-offs
- Scalability and performance strategies
- Security and reliability decisions

Most of these decisions:
- Live in Slack threads or PR discussions
- Lose context over time
- Are rarely revisited
- Never feed back into future decisions

**DecisionVault closes this loop by making decisions queryable, measurable, and outcome-aware.**

---

## Core Capabilities

### 1. Decision Memory
Each decision captures:
- Context
- Constraints
- Options considered
- Final choice
- Risk level
- Tags
- Timestamp

Decisions are embedded into vector space to support semantic retrieval beyond keyword matching.

---

### 2. Outcome-Aware Retrieval
Decision queries combine:
- Vector similarity (pgvector + cosine similarity)
- Multi-field embeddings (context, constraints, rationale)
- Historical outcome success rates

Final score formula (simplified):

final_score = vector_similarity × outcome_factor


> The system answers not just *“what’s similar?”*  
> but *“what worked before?”*

---

### 3. Full Audit Trail
Every system interaction is auditable:
- Decision creation
- Embedding jobs
- Similarity queries
- Drift analysis requests

Each audit record stores:
- Inputs
- Outputs
- Metadata
- Execution time

This mirrors real internal governance, observability, and compliance requirements.

---

### 4. Decision Drift Analytics
DecisionVault analyzes how decision patterns evolve over time:
- **Tag drift** — which topics rise or fade
- **Risk drift** — changes in risk tolerance
- **Outcome drift** — success rates per quarter

All drift endpoints are **dashboard-ready** and designed for visualization.

---

### 5. Background Processing Architecture
- Redis + RQ for embedding generation
- Idempotent job design
- Clean separation between API and workers
- Deterministic embeddings for offline development  
  (LLM providers can be swapped in without changing retrieval logic)

---

## Architecture Overview

FastAPI API
│
├── PostgreSQL + pgvector
│ ├── decisions
│ ├── decision_embeddings
│ ├── outcomes
│ └── audit_logs
│
├── Redis
│ └── RQ Worker (embedding jobs)
│
└── Vector Retrieval Layer
└── Outcome-aware scoring


---

## API Highlights

### Query decisions
```http
POST /query
Semantic, outcome-aware decision retrieval.

Similar decisions
GET /decisions/{id}/similar
Find decisions similar to a known decision.

Decision drift analytics
GET /drift/summary
GET /drift/tags
GET /drift/outcomes
GET /drift/risk
Audit logs
GET /audit/recent
Tech Stack
Backend: FastAPI, SQLAlchemy

Database: PostgreSQL + pgvector

Background Jobs: Redis + RQ

Embeddings: Deterministic stub (OpenAI-ready)

Containerization: Docker Compose

Architecture Style: Backend-first, domain-driven, audit-friendly

Getting Started
docker compose up -d --build
API available at:

http://localhost:8006
Swagger UI:

http://localhost:8006/docs
Seed Data (for Drift & Similarity)
docker compose exec api python -m app.scripts.seed_drift
Future Extensions
Real LLM embeddings (OpenAI / Azure / local)

UI dashboard for drift visualization

Decision confidence decay over time

Team-based decision ownership

Approval and review workflows

Author
Mohammad Yazdkhasti
Backend systems engineer focused on AI-assisted decision intelligence, audit-ready architectures, and production-grade engineering platforms.

