from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.decision import Decision
from app.models.outcome import Outcome
from app.schemas.outcome import OutcomeCreate, OutcomeRead

router = APIRouter(prefix="/decisions", tags=["outcomes"])


@router.post("/{decision_id}/outcomes", response_model=OutcomeRead, status_code=201)
def add_outcome(decision_id: int, payload: OutcomeCreate):
    with SessionLocal() as db:
        decision = db.get(Decision, decision_id)
        if not decision:
            raise HTTPException(status_code=404, detail="Decision not found")

        outcome = Outcome(
            decision_id=decision_id,
            status=payload.status,
            impact=payload.impact,
            notes=payload.notes.strip(),
        )
        db.add(outcome)
        db.commit()
        db.refresh(outcome)
        return outcome


@router.get("/{decision_id}/outcomes", response_model=list[OutcomeRead])
def list_outcomes(decision_id: int):
    with SessionLocal() as db:
        stmt = select(Outcome).where(Outcome.decision_id == decision_id).order_by(Outcome.recorded_at.desc())
        return list(db.scalars(stmt).all())
