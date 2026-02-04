from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from typing import Dict

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.decision import Decision
from app.models.outcome import Outcome


def _quarter_key(dt: datetime) -> str:
    q = (dt.month - 1) // 3 + 1
    return f"{dt.year}-Q{q}"


def compute_drift(db: Session, domain: str, limit_tags: int = 10) -> dict:
    domain = domain.strip().lower()

    # Pull decisions for domain
    decisions = db.scalars(
        select(Decision).where(func.lower(Decision.domain) == domain)
    ).all()

    # Group decisions by quarter
    by_q: Dict[str, list[Decision]] = defaultdict(list)
    for d in decisions:
        by_q[_quarter_key(d.created_at)].append(d)

    # Outcomes grouped by decision_id
    outcomes = db.execute(
        select(Outcome.decision_id, Outcome.status, Outcome.recorded_at)
    ).all()

    outcomes_by_decision: Dict[int, list[str]] = defaultdict(list)
    for decision_id, status, _ in outcomes:
        outcomes_by_decision[int(decision_id)].append(str(status))

    # Build drift metrics per quarter
    timeline = []
    for q in sorted(by_q.keys()):
        ds = by_q[q]

        # Top tags (PowerShell-friendly keys)
        tags_counter = Counter()
        for d in ds:
            for t in (d.tags or []):
                tags_counter[str(t).lower()] += 1

        top_tags = [
            {"Tag": k, "Count": int(v)}
            for k, v in tags_counter.most_common(limit_tags)
        ]

        # Risk distribution
        risk_counter = Counter([str(d.risk_level).lower() for d in ds])
        risk = {
            "low": int(risk_counter.get("low", 0)),
            "medium": int(risk_counter.get("medium", 0)),
            "high": int(risk_counter.get("high", 0)),
        }

        # Outcome success rate
        total_outcomes = 0
        success_outcomes = 0
        for d in ds:
            statuses = outcomes_by_decision.get(d.id, [])
            total_outcomes += len(statuses)
            success_outcomes += sum(1 for s in statuses if s == "success")

        success_rate = (success_outcomes / total_outcomes) if total_outcomes > 0 else None

        timeline.append(
            {
                "period": q,
                "decisions": len(ds),
                "top_tags": top_tags,
                "risk_distribution": risk,
                "outcome_success_rate": round(success_rate, 4) if success_rate is not None else None,
                "outcomes_count": total_outcomes,
            }
        )

    return {
        "domain": domain,
        "period": "quarter",
        "timeline": timeline,
    }
