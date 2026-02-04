from __future__ import annotations

from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Outcome(Base):
    __tablename__ = "outcomes"

    id: Mapped[int] = mapped_column(primary_key=True)

    decision_id: Mapped[int] = mapped_column(
        ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # success | partial | failure
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)

    # flexible metrics: {"downtime_minutes": 20, "cost_saved_usd": 5000, ...}
    impact: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    notes: Mapped[str] = mapped_column(String(500), nullable=False, default="")

    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
