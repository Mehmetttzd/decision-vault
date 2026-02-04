from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.audit import AuditLog

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/recent")
def recent_audit(limit: int = 20):
    limit = min(max(limit, 1), 100)
    with SessionLocal() as db:
        stmt = select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)
        logs = db.scalars(stmt).all()

        return [
            {
                "id": a.id,
                "event_type": a.event_type,
                "created_at": a.created_at,
                "request": a.request,
                "response": a.response,
                "meta": a.meta,
            }
            for a in logs
        ]
