from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Dict

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.decision import Decision
from app.models.outcome import Outcome
from app.workers.embed_decision import embed_decision


def dt(s: str) -> datetime:
    # Parse ISO-like: "2025-02-10"
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


SEED: List[Dict] = [
    # 2025 Q1
    {
        "created_at": "2025-02-10",
        "title": "Kafka vs Redis Streams for internal events",
        "domain": "architecture",
        "context": "We need async events between services for order processing and notifications.",
        "constraints": "Small team, low ops overhead, budget limited, at-least-once delivery acceptable.",
        "rationale": "Redis Streams provides faster implementation and simpler ops. Kafka reserved for higher scale later.",
        "options": ["Kafka", "Redis Streams", "RabbitMQ"],
        "chosen_option": "Redis Streams",
        "tags": ["event-driven", "messaging", "microservices"],
        "risk_level": "medium",
        "outcomes": [
            ("success", {"latency_ms": 12, "ops_overhead": "low"}, "Shipped quickly; monitoring for consumer lag."),
        ],
    },
    {
        "created_at": "2025-03-18",
        "title": "REST vs gRPC for internal APIs",
        "domain": "architecture",
        "context": "We need service-to-service API design for internal platform services.",
        "constraints": "Mixed languages, debugging simplicity, developer onboarding matters.",
        "rationale": "Start with REST for ergonomics and debugging; revisit gRPC for high-throughput paths.",
        "options": ["REST", "gRPC"],
        "chosen_option": "REST",
        "tags": ["api", "rest", "platform"],
        "risk_level": "low",
        "outcomes": [
            ("success", {"dev_velocity": "high"}, "Lower friction and faster onboarding."),
            ("partial", {"perf_gap": "moderate"}, "Some endpoints later needed optimization."),
        ],
    },

    # 2025 Q2
    {
        "created_at": "2025-04-22",
        "title": "JWT vs Session Cookies for internal admin portal",
        "domain": "architecture",
        "context": "We need auth for an internal admin portal with RBAC.",
        "constraints": "Secure revocation, CSRF protection, minimal infra.",
        "rationale": "Session cookies with server-side sessions simplify revocation and reduce token leakage risk.",
        "options": ["JWT", "Session Cookies"],
        "chosen_option": "Session Cookies",
        "tags": ["auth", "security", "rbac"],
        "risk_level": "medium",
        "outcomes": [
            ("success", {"security_incidents": 0}, "Revocation and auditing were straightforward."),
        ],
    },
    {
        "created_at": "2025-06-05",
        "title": "Monolith-first vs Microservices-early",
        "domain": "architecture",
        "context": "We are starting a new product and need an architecture strategy.",
        "constraints": "Small team, fast iteration, unclear domain boundaries.",
        "rationale": "Begin modular monolith to learn domain boundaries, then split only when needed.",
        "options": ["Monolith-first", "Microservices-early"],
        "chosen_option": "Monolith-first",
        "tags": ["monolith", "microservices", "delivery"],
        "risk_level": "low",
        "outcomes": [
            ("success", {"time_to_market_weeks": 6}, "Faster delivery; boundaries clarified before splitting."),
        ],
    },

    # 2025 Q3
    {
        "created_at": "2025-07-14",
        "title": "Cache-aside vs Write-through for hot reads",
        "domain": "architecture",
        "context": "We need to reduce DB load for frequently read endpoints.",
        "constraints": "Correctness matters; cache invalidation must be manageable.",
        "rationale": "Cache-aside gives flexibility; add explicit invalidation on writes and TTL safeguards.",
        "options": ["Cache-aside", "Write-through"],
        "chosen_option": "Cache-aside",
        "tags": ["caching", "performance", "redis"],
        "risk_level": "medium",
        "outcomes": [
            ("partial", {"db_load_reduction_pct": 35}, "Helped, but invalidation was tricky in a few flows."),
            ("failure", {"stale_reads": "sporadic"}, "One incident due to missing invalidation in edge case."),
        ],
    },
    {
        "created_at": "2025-08-26",
        "title": "Postgres schema: shared vs isolated for multi-tenant",
        "domain": "architecture",
        "context": "We need multi-tenant support for B2B clients.",
        "constraints": "Strong isolation, simple ops, cost control.",
        "rationale": "Shared schema with tenant_id + row-level controls first; isolate large tenants later if needed.",
        "options": ["Shared schema", "Isolated schema per tenant"],
        "chosen_option": "Shared schema",
        "tags": ["multi-tenant", "postgres", "security"],
        "risk_level": "high",
        "outcomes": [
            ("success", {"cost_control": "good"}, "Worked well for early tenants; added tenant-aware indexing."),
            ("partial", {"complexity": "medium"}, "Required careful query patterns and testing."),
        ],
    },

    # 2025 Q4
    {
        "created_at": "2025-10-03",
        "title": "Adopt OpenTelemetry now vs later",
        "domain": "architecture",
        "context": "We need better tracing across services for debugging and performance.",
        "constraints": "Time cost, instrumentation effort, learning curve.",
        "rationale": "Adopt early with minimal instrumentation baseline; expand traces incrementally.",
        "options": ["Adopt now", "Adopt later"],
        "chosen_option": "Adopt now",
        "tags": ["observability", "tracing", "otel"],
        "risk_level": "medium",
        "outcomes": [
            ("success", {"mttr_improved": True}, "Improved incident debugging; rollout was smooth."),
        ],
    },
    {
        "created_at": "2025-11-19",
        "title": "Rate limiting: token bucket vs leaky bucket",
        "domain": "architecture",
        "context": "We need rate limiting on public endpoints and internal tooling.",
        "constraints": "Fairness, simplicity, predictable behavior.",
        "rationale": "Token bucket handles bursts more gracefully and is easy to reason about.",
        "options": ["Token bucket", "Leaky bucket"],
        "chosen_option": "Token bucket",
        "tags": ["rate-limiting", "api", "security"],
        "risk_level": "low",
        "outcomes": [
            ("success", {"incidents": 0}, "Reduced abuse and stabilized traffic spikes."),
        ],
    },

    # 2026 Q1
    {
        "created_at": "2026-01-08",
        "title": "Feature flags: buy vs build",
        "domain": "architecture",
        "context": "We need safe rollout and experimentation controls.",
        "constraints": "Budget constraints but reliability important.",
        "rationale": "Start with a simple in-house solution for core toggles; migrate to vendor if requirements grow.",
        "options": ["Buy (LaunchDarkly-style)", "Build basic flags"],
        "chosen_option": "Build basic flags",
        "tags": ["feature-flags", "delivery", "experimentation"],
        "risk_level": "medium",
        "outcomes": [
            ("partial", {"dev_effort": "moderate"}, "Worked for toggles; lacked advanced targeting."),
        ],
    },
    {
        "created_at": "2026-02-01",
        "title": "Queue choice: Redis Streams vs RabbitMQ for background jobs",
        "domain": "architecture",
        "context": "We need background processing for emails, indexing, and scheduled tasks.",
        "constraints": "Operational simplicity, retries, visibility, low overhead.",
        "rationale": "RabbitMQ provides mature semantics and visibility; overhead is acceptable for our needs.",
        "options": ["Redis Streams", "RabbitMQ"],
        "chosen_option": "RabbitMQ",
        "tags": ["queue", "background-jobs", "messaging"],
        "risk_level": "medium",
        "outcomes": [
            ("success", {"retries": "stable"}, "Improved reliability and observability of job processing."),
        ],
    },
]


def main() -> None:
    with SessionLocal() as db:
        # Avoid duplicate inserts if run multiple times:
        existing_titles = set(db.scalars(select(Decision.title)).all())

        created_ids = []

        for item in SEED:
            if item["title"] in existing_titles:
                continue

            d = Decision(
                title=item["title"],
                domain=item["domain"],
                context=item["context"],
                constraints=item["constraints"],
                rationale=item["rationale"],
                options=item["options"],
                chosen_option=item["chosen_option"],
                tags=item["tags"],
                risk_level=item["risk_level"],
                created_at=dt(item["created_at"]),
            )
            db.add(d)
            db.flush()  # assign id without full commit

            # outcomes
            for status, impact, notes in item.get("outcomes", []):
                o = Outcome(
                    decision_id=d.id,
                    status=status,
                    impact=impact,
                    notes=notes,
                    recorded_at=d.created_at,
                )
                db.add(o)

            created_ids.append(d.id)

        db.commit()

    # Generate embeddings synchronously (deterministic + fast)
    for decision_id in created_ids:
        embed_decision(decision_id)

    print(f"Seed complete. Inserted {len(created_ids)} decisions and embeddings.")


if __name__ == "__main__":
    main()
