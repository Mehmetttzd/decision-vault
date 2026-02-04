from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.audit import AuditLog
from app.models.decision import Decision
from app.models.outcome import Outcome
from app.schemas.similar import SimilarResponse, SimilarItem
from app.routes.query import compute_outcome_stats  # reuse existing function

router = APIRouter(prefix="/decisions", tags=["decisions"])


@router.get("/{decision_id}/similar", response_model=SimilarResponse)
def similar_decisions(decision_id: int, limit: int = 5):
    limit = min(max(limit, 1), 20)
    t0 = datetime.utcnow()

    with SessionLocal() as db:
        src = db.get(Decision, decision_id)
        if not src:
            raise HTTPException(status_code=404, detail="Decision not found")

        from app.services.retrieval import similar_to_decision

        hits = similar_to_decision(db, decision_id=decision_id, limit=limit)

        ids = [other_id for other_id, _, _ in hits]
        decisions = {}
        if ids:
            for d in db.scalars(select(Decision).where(Decision.id.in_(ids))).all():
                decisions[d.id] = d

        outcome_stats = compute_outcome_stats(db, ids)

        items = []
        for other_id, base_score, sims in hits:
            d = decisions.get(other_id)
            if not d:
                continue

            stats = outcome_stats.get(other_id)
            success_rate = stats.success_rate if stats else 0.0
            outcome_factor = 0.8 + 0.4 * float(success_rate)
            final_score = float(base_score) * float(outcome_factor)

            items.append(
                SimilarItem(
                    decision_id=d.id,
                    title=d.title,
                    domain=d.domain,
                    score=round(final_score, 4),
                    base_score=round(float(base_score), 4),
                    outcome_factor=round(float(outcome_factor), 4),
                    sims=sims,
                )
            )

        items.sort(key=lambda x: x.score, reverse=True)

        resp = SimilarResponse(
            source_decision_id=decision_id,
            items=items,
            notes=["Vector similarity (pgvector cosine) + outcome-aware boost."],
        )

        db.add(
            AuditLog(
                event_type="similarity_lookup",
                request={"source_decision_id": decision_id, "limit": limit},
                response={"returned": len(items)},
                meta={
                    "elapsed_ms": int((datetime.utcnow() - t0).total_seconds() * 1000),
                    "retrieval": "pgvector_cosine",
                },
            )
        )
        db.commit()

        return resp
