from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter
from sqlalchemy import select, func, case

from app.db.session import SessionLocal
from app.models.decision import Decision
from app.models.audit import AuditLog
from app.models.outcome import Outcome
from app.schemas.query import (
    QueryRequest,
    QueryResponse,
    SimilarDecision,
    HistoricalOutcome,
)

router = APIRouter(tags=["ai"])


def compute_outcome_stats(db, decision_ids: list[int]) -> dict[int, HistoricalOutcome]:
    """
    Returns per-decision outcome stats.
    If no outcomes for a decision, it won't appear in the dict.
    """
    if not decision_ids:
        return {}

    stmt = (
        select(
            Outcome.decision_id.label("decision_id"),
            func.count().label("total"),
            func.sum(case((Outcome.status == "success", 1), else_=0)).label("success"),
            func.sum(case((Outcome.status == "partial", 1), else_=0)).label("partial"),
            func.sum(case((Outcome.status == "failure", 1), else_=0)).label("failure"),
        )
        .where(Outcome.decision_id.in_(decision_ids))
        .group_by(Outcome.decision_id)
    )

    rows = db.execute(stmt).all()
    stats: dict[int, HistoricalOutcome] = {}

    for r in rows:
        total = int(r.total or 0)
        success = int(r.success or 0)
        partial = int(r.partial or 0)
        failure = int(r.failure or 0)
        success_rate = (success / total) if total > 0 else 0.0

        stats[int(r.decision_id)] = HistoricalOutcome(
            total=total,
            success=success,
            partial=partial,
            failure=failure,
            success_rate=round(success_rate, 4),
        )

    return stats


@router.post("/query", response_model=QueryResponse)
def query_decisions(payload: QueryRequest):
    t0 = datetime.utcnow()

    domain = payload.domain.strip().lower()
    tags = [t.strip().lower() for t in payload.tags]

    with SessionLocal() as db:
        # 1) Vector-based base scoring
        from app.services.retrieval import vector_search_decisions

        vector_hits = vector_search_decisions(
            db,
            domain=domain,
            context=payload.context,
            constraints=payload.constraints,
            rationale_hint="",   # can be extended later
            tags=tags,
            limit=payload.limit,
        )

        decision_ids = [decision_id for decision_id, _, _ in vector_hits]
        decisions: dict[int, Decision] = {}

        if decision_ids:
            stmt = select(Decision).where(Decision.id.in_(decision_ids))
            for d in db.scalars(stmt).all():
                decisions[d.id] = d

        # 2) Outcome stats for boost
        outcome_stats = compute_outcome_stats(db, decision_ids)

        results: list[SimilarDecision] = []
        for decision_id, base_score, debug in vector_hits:
            d = decisions.get(decision_id)
            if not d:
                continue

            stats = outcome_stats.get(decision_id)
            success_rate = stats.success_rate if stats else 0.0

            outcome_factor = 0.8 + 0.4 * float(success_rate)
            final_score = float(base_score) * float(outcome_factor)

            results.append(
                SimilarDecision(
                    decision_id=d.id,
                    title=d.title,
                    domain=d.domain,
                    score=round(final_score, 4),
                    base_score=round(float(base_score), 4),
                    outcome_factor=round(float(outcome_factor), 4),
                    historical_outcome=stats,
                    sims=debug,
                )
            )

        results.sort(key=lambda x: x.score, reverse=True)

        best = results[0].score if results else 0.0
        confidence = min(0.2 + best, 0.95) if results else 0.1

        response = QueryResponse(
            top_similar_decisions=results,
            confidence_score=round(float(confidence), 4),
            notes=[
                "Scoring v2: pgvector similarity (context/constraints/rationale) + outcome-aware boost.",
                "Stub embeddings are used now; swap provider later without changing retrieval logic.",
            ],
        )

        audit = AuditLog(
            event_type="query",
            request=payload.model_dump(),
            response=response.model_dump(),
            meta={
    "scoring_version": "v2_pgvector_outcome_boost",
    "elapsed_ms": int((datetime.utcnow() - t0).total_seconds() * 1000),
    "boost_applied": True,
    "retrieval": "pgvector_cosine",
    "top_debug": results[0].sims if results else None,
},
        )
        db.add(audit)
        db.commit()

        return response
