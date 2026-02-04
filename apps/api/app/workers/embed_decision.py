from __future__ import annotations

from sqlalchemy import delete

from app.db.session import SessionLocal
from app.models.decision import Decision
from app.models.decision_embedding import DecisionEmbedding
from app.services.embeddings import embed_text, build_embedding_text


EMBED_KINDS = ("context", "constraints", "rationale")


def embed_decision(decision_id: int) -> None:
    """
    Background job:
    - load decision
    - generate 3 embeddings
    - replace existing embeddings (idempotent)
    """
    with SessionLocal() as db:
        decision = db.get(Decision, decision_id)
        if not decision:
            return

        # Idempotency: delete old embeddings
        db.execute(
            delete(DecisionEmbedding).where(
                DecisionEmbedding.decision_id == decision_id
            )
        )

        for kind in EMBED_KINDS:
            text = build_embedding_text(
                kind,
                domain=decision.domain,
                context=decision.context,
                constraints=decision.constraints,
                rationale=decision.rationale,
                chosen_option=decision.chosen_option,
                tags=decision.tags or [],
            )

            vector = embed_text(text)

            emb = DecisionEmbedding(
                decision_id=decision_id,
                kind=kind,
                vector=vector,
            )
            db.add(emb)

        db.commit()
