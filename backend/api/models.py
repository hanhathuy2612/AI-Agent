from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, field_validator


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


# ==== Kids content planning models ====


class KidsPlanRequest(BaseModel):
    """
    Request body for API /api/kids/plan.
    Maps 1-1 with KidsCenterProfile in backend.kids_content_strategy.
    """

    location: str
    sub_niche: Literal["kindergarten", "primary", "teen"] = "primary"
    competition_level: Literal["low", "medium", "high"] = "medium"
    main_goal: Literal[
        "new_enrollments", "fill_existing_classes", "retention_upsell"
    ] = "new_enrollments"
    current_classes: int = 1
    avg_students_per_class: int = 10
    usp: Optional[str] = None
    pricing_level: Literal["low", "medium", "high"] = "medium"
    brand_stage: Literal["new", "growing", "established"] = "growing"
    tone: Literal["friendly", "parent_focus", "teacher_voice"] = "parent_focus"


class KidsStrategyPillarOption(BaseModel):
    name: str
    description: str
    angles: List[str]


class KidsStrategyOption(BaseModel):
    id: str
    name: str
    main_goal: str
    core_message: str
    target_parent: str
    pillars: List[KidsStrategyPillarOption]

    @field_validator("target_parent", mode="before")
    @classmethod
    def coerce_target_parent_to_str(cls, v: object) -> str:
        """
        LLM sometimes outputs target_parent as a dictionary.
        Automatically serialize to string to avoid validation errors.
        """
        if isinstance(v, dict):
            parts = [f"{k}: {val}" for k, val in v.items()]
            return "; ".join(parts)
        return str(v)


class KidsCalendarDayEntry(BaseModel):
    day: int
    content_type: str
    pillar: str
    objective: str
    idea: str


class KidsCalendarOption(BaseModel):
    id: str
    label: str
    frequency_level: Literal["low", "high"]
    posts_per_week: int
    days: List[KidsCalendarDayEntry]


class KidsContentPlanResponse(BaseModel):
    profile: Dict[str, Any]
    strategies: List[KidsStrategyOption]
    calendars: List[KidsCalendarOption]


# ==== Post templates (khung bài) and draft (full bài) ====


class PostTemplateOption(BaseModel):
    id: str
    version_label: str
    hook: str
    main_points: List[str]
    cta: str
    visual_idea: str
    hashtags: List[str]


class KidsPostTemplatesRequest(BaseModel):
    profile: KidsPlanRequest
    day_entry: KidsCalendarDayEntry
    num_versions: int = 3


class KidsPostTemplatesResponse(BaseModel):
    post_templates: List[PostTemplateOption]


class PostDraft(BaseModel):
    version_label: str
    body: str
    hashtags: List[str]


class KidsPostDraftRequest(BaseModel):
    profile: KidsPlanRequest
    day_entry: KidsCalendarDayEntry
    template: Optional[PostTemplateOption] = None
    num_versions: int = 2


class KidsPostDraftResponse(BaseModel):
    drafts: List[PostDraft]


# ==== Save plan to database (PostgreSQL) ====


class KidsPlanSaveRequest(BaseModel):
    plan: KidsContentPlanResponse
    profile: KidsPlanRequest
    title: Optional[str] = None


class KidsPlanSaveResponse(BaseModel):
    id: str
    saved_at: str


class SavedPlanItem(BaseModel):
    id: str
    title: str
    created_at: Optional[str] = None


class SavedPlanListResponse(BaseModel):
    items: List[SavedPlanItem]


class SavedPlanDetailResponse(BaseModel):
    id: str
    title: str
    profile: KidsPlanRequest
    plan: KidsContentPlanResponse
    created_at: Optional[str] = None
