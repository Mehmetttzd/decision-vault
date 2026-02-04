from __future__ import annotations

from typing import List, Dict, Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    domain: str = Field(..., min_length=2, max_length=50)
    context: str = Field(..., min_length=10)
    constraints: str = Field(..., min_length=5)
    tags: List[str] = Field(default_factory=list)
    limit: int = Field(5, ge=1, le=20)


class HistoricalOutcome(BaseModel):
    total: int
    success: int
    partial: int
    failure: int
    success_rate: float


class SimilarDecision(BaseModel):
    decision_id: int
    title: str
    domain: str
    score: float
    base_score: float
    outcome_factor: float
    historical_outcome: Optional[HistoricalOutcome] = None
    sims: dict | None = None


class QueryResponse(BaseModel):
    top_similar_decisions: List[SimilarDecision]
    confidence_score: float
    notes: List[str] = []
