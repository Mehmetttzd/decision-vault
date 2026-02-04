from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import SessionLocal
from app.models.decision import Decision
from app.schemas.decision import DecisionCreate, DecisionRead
from app.models.audit import AuditLog
from app.workers.queue import default_queue
from app.workers.embed_decision import embed_decision


router = APIRouter(prefix="/decisions", tags=["decisions"])


@router.post("", response_model=DecisionRead, status_code=201)
def create_decision(payload: DecisionCreate):
    # 1) Create & commit the decision (DB-only)
    with SessionLocal() as db:
        decision = Decision(
            title=payload.title.strip(),
            domain=payload.domain.strip().lower(),
            context=payload.context.strip(),
            constraints=payload.constraints.strip(),
            rationale=payload.rationale.strip(),
            options=payload.options,
            chosen_option=payload.chosen_option.strip(),
            tags=[t.strip().lower() for t in payload.tags],
            risk_level=payload.risk_level,
        )
        db.add(decision)
        db.commit()
        db.refresh(decision)

        decision_id = decision.id  # store primitive id (safe)
        decision_response = decision  # ORM object still valid for response

    # 2) Enqueue job (outside DB transaction)
    job = default_queue.enqueue(embed_decision, decision_id)

    # 3) Write audit log in a NEW session (clean boundary)
    with SessionLocal() as db:
        db.add(
            AuditLog(
                event_type="embed_enqueued",
                request={"decision_id": decision_id},
                response={"job_id": job.id},
                meta={"queue": "default"},
            )
        )
        db.commit()

    return decision_response


@router.get("", response_model=list[DecisionRead])
def list_decisions(limit: int = 50, offset: int = 0):
    limit = min(max(limit, 1), 200)
    offset = max(offset, 0)

    with SessionLocal() as db:
        stmt = (
            select(Decision)
            .order_by(Decision.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(db.scalars(stmt).all())


@router.get("/{decision_id}", response_model=DecisionRead)
def get_decision(decision_id: int):
    with SessionLocal() as db:
        decision = db.get(Decision, decision_id)
        if not decision:
            raise HTTPException(status_code=404, detail="Decision not found")
        return decision
