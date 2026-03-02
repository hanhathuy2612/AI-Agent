from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel


class JobCreate(BaseModel):
    user_request: str


JobStatusValue = Literal["pending", "running", "done", "error"]


class JobStatus(BaseModel):
    id: str
    status: JobStatusValue
    result: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime


StepName = Literal["planner", "code", "review", "critic", "job"]
PhaseName = Literal["started", "finished", "log", "error"]


class AgentEvent(BaseModel):
    job_id: str
    step: StepName
    phase: PhaseName
    message: str
    timestamp: datetime
    payload: Optional[Dict[str, Any]] = None


class JobCreatedResponse(BaseModel):
    job_id: str
