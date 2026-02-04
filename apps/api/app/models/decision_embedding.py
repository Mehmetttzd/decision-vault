from __future__ import annotations

from datetime import datetime
from sqlalchemy import ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from pgvector.sqlalchemy import Vector

from app.db.base import Base


class DecisionEmbedding(Base):
    __tablename__ = "decision_embeddings"
    __table_args__ = (
        UniqueConstraint("decision_id", "kind", name="uq_decision_kind"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    decision_id: Mapped[int] = mapped_column(ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False, index=True)

    # kind = "context" | "constraints" | "rationale"
    kind: Mapped[str] = mapped_column(nullable=False)

    # Use a standard embedding size; 1536 is common (OpenAI text-embedding-3-small).
    # We can change later if you choose another model.
    vector: Mapped[list[float]] = mapped_column(Vector(1536), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )

    decision: Mapped["Decision"] = relationship(back_populates="embeddings")
