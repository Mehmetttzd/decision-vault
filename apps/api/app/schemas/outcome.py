from __future__ import annotations

from datetime import datetime
from typing import Dict, Literal

from pydantic import BaseModel, Field, ConfigDict


OutcomeStatus = Literal["success", "partial", "failure"]


class OutcomeCreate(BaseModel):
    status: OutcomeStatus
    impact: Dict = Field(default_factory=dict)
    notes: str = Field(default="", max_length=500)


class OutcomeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    decision_id: int
    status: str
    impact: Dict
    notes: str
    recorded_at: datetime
