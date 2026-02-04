from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class SimilarItem(BaseModel):
    decision_id: int
    title: str
    domain: str

    score: float
    base_score: float
    outcome_factor: float

    sims: dict | None = None


class SimilarResponse(BaseModel):
    source_decision_id: int
    items: list[SimilarItem]
    notes: list[str] = []
