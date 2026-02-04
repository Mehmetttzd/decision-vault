from fastapi import APIRouter
from sqlalchemy import text

from app.db.session import SessionLocal

router = APIRouter(tags=["health"])


@router.get("/health/db")
def health_db():
    # Simple, fast DB ping.
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"db": "ok"}
