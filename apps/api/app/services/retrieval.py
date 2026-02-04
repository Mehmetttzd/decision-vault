from __future__ import annotations

from typing import Dict, List, Tuple

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.decision import Decision
from app.models.decision_embedding import DecisionEmbedding
from app.services.embeddings import embed_text, build_embedding_text


def _sim_from_distance(distance_expr):
    # similarity = 1 / (1 + distance)
    return 1.0 / (1.0 + distance_expr)


def vector_search_decisions(
    db: Session,
    *,
    domain: str,
    context: str,
    constraints: str,
    rationale_hint: str = "",
    tags: list[str] | None = None,
    limit: int = 5,
) -> List[Tuple[int, float, Dict]]:
    """
    Returns list of (decision_id, base_score, debug_meta)

    base_score is average similarity across 3 embedding kinds:
    context / constraints / rationale

    Uses pgvector distance via SQLAlchemy so vectors bind correctly.
    """
    tags = tags or []
    domain = domain.strip().lower()

    # Build 3 query embedding texts
    q_context_text = build_embedding_text(
        "context",
        domain=domain,
        context=context,
        constraints=constraints,
        rationale=rationale_hint or "",
        chosen_option="",
        tags=tags,
    )
    q_constraints_text = build_embedding_text(
        "constraints",
        domain=domain,
        context=context,
        constraints=constraints,
        rationale=rationale_hint or "",
        chosen_option="",
        tags=tags,
    )
    q_rationale_text = build_embedding_text(
        "rationale",
        domain=domain,
        context=context,
        constraints=constraints,
        rationale=rationale_hint or "",
        chosen_option="",
        tags=tags,
    )

    v_context = embed_text(q_context_text)
    v_constraints = embed_text(q_constraints_text)
    v_rationale = embed_text(q_rationale_text)

    # For each kind: compute similarity using L2 distance, then aggregate per decision.
    # NOTE: pgvector sqlalch provides `.l2_distance(vector)` method.
    def top_for_kind(kind: str, qvec: list[float]):
        dist = DecisionEmbedding.vector.cosine_distance(qvec)
        sim = _sim_from_distance(dist).label("sim")

        stmt = (
            select(
                DecisionEmbedding.decision_id.label("decision_id"),
                sim,
            )
            .join(Decision, Decision.id == DecisionEmbedding.decision_id)
            .where(func.lower(Decision.domain) == domain)
            .where(DecisionEmbedding.kind == kind)
            .order_by(sim.desc())
            .limit(limit * 5)
        )
        return db.execute(stmt).all()

    rows_c = top_for_kind("context", v_context)
    rows_k = top_for_kind("constraints", v_constraints)
    rows_r = top_for_kind("rationale", v_rationale)

    combined: Dict[int, Dict[str, float]] = {}

    def add(rows, key):
        for decision_id, sim in rows:
            d = combined.setdefault(int(decision_id), {})
            d[key] = float(sim or 0.0)

    add(rows_c, "context")
    add(rows_k, "constraints")
    add(rows_r, "rationale")

    scored: List[Tuple[int, float, Dict]] = []
    for decision_id, sims in combined.items():
        # average across all 3 (missing kinds count as 0)
        base = (sims.get("context", 0.0) + sims.get("constraints", 0.0) + sims.get("rationale", 0.0)) / 3.0
        scored.append((decision_id, base, sims))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]
def similar_to_decision(
    db: Session,
    *,
    decision_id: int,
    limit: int = 5,
) -> List[Tuple[int, float, Dict]]:
    """
    Find similar decisions to an existing decision using embeddings.
    Returns list of (other_decision_id, base_score, debug_sims).
    """
    # Load the decision + its 3 embeddings
    d = db.get(Decision, decision_id)
    if not d:
        return []

    # Fetch embeddings for this decision
    stmt = select(DecisionEmbedding).where(DecisionEmbedding.decision_id == decision_id)
    embs = db.scalars(stmt).all()

    by_kind = {e.kind: e for e in embs}
    if not by_kind:
        return []

    domain = d.domain.lower()

    def top_for_kind(kind: str, qvec: list[float]):
        dist = DecisionEmbedding.vector.cosine_distance(qvec)
        sim = _sim_from_distance(dist).label("sim")

        stmt = (
            select(
                DecisionEmbedding.decision_id.label("decision_id"),
                sim,
            )
            .join(Decision, Decision.id == DecisionEmbedding.decision_id)
            .where(func.lower(Decision.domain) == domain)
            .where(DecisionEmbedding.kind == kind)
            .where(DecisionEmbedding.decision_id != decision_id)  # exclude itself
            .order_by(sim.desc())
            .limit(limit * 5)
        )
        return db.execute(stmt).all()

    rows_c = top_for_kind("context", list(by_kind.get("context").vector))
    rows_k = top_for_kind("constraints", list(by_kind.get("constraints").vector))
    rows_r = top_for_kind("rationale", list(by_kind.get("rationale").vector))

    combined: Dict[int, Dict[str, float]] = {}

    def add(rows, key):
        for other_id, sim in rows:
            dct = combined.setdefault(int(other_id), {})
            dct[key] = float(sim or 0.0)

    add(rows_c, "context")
    add(rows_k, "constraints")
    add(rows_r, "rationale")

    scored: List[Tuple[int, float, Dict]] = []
    for other_id, sims in combined.items():
        base = (sims.get("context", 0.0) + sims.get("constraints", 0.0) + sims.get("rationale", 0.0)) / 3.0
        scored.append((other_id, base, sims))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]
