from __future__ import annotations

from datetime import datetime
from typing import List, Literal

from pydantic import BaseModel, Field, ConfigDict


RiskLevel = Literal["low", "medium", "high"]


class DecisionCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    domain: str = Field(..., min_length=2, max_length=50)

    context: str = Field(..., min_length=10)
    constraints: str = Field(..., min_length=5)
    rationale: str = Field(..., min_length=5)

    options: List[str] = Field(default_factory=list)
    chosen_option: str = Field(..., min_length=2, max_length=200)

    tags: List[str] = Field(default_factory=list)
    risk_level: RiskLevel = "medium"


class DecisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    domain: str

    context: str
    constraints: str
    rationale: str

    options: List[str]
    chosen_option: str

    tags: List[str]
    risk_level: str

    created_at: datetime
