from __future__ import annotations

import asyncio
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Dict, List
from uuid import uuid4

from fastapi import (
    BackgroundTasks,
    FastAPI,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .agent_runner import AgentRunner, AgentRunnerDeps
from .models import (
    AgentEvent,
    JobCreate,
    JobCreatedResponse,
    JobStatus,
    KidsContentPlanResponse,
    KidsPlanRequest,
    KidsPlanSaveRequest,
    KidsPlanSaveResponse,
    KidsPostDraftRequest,
    KidsPostDraftResponse,
    KidsPostTemplatesRequest,
    KidsPostTemplatesResponse,
    SavedPlanDetailResponse,
    SavedPlanItem,
    SavedPlanListResponse,
)
from .ws_manager import ConnectionManager
from ..db import close_db, get_plan, init_db, list_plans, save_plan
from ..db_migrate import run_migrations
from ..exporters import export_calendar_to_csv
from ..kids_content_strategy import KidsCenterProfile, KidsContentStrategyService
from ..marketing_writer import write_drafts


@asynccontextmanager
async def lifespan(app: FastAPI):
    loop = asyncio.get_running_loop()

    jobs: Dict[str, JobStatus] = {}
    job_events: Dict[str, List[AgentEvent]] = defaultdict(list)
    manager = ConnectionManager()

    deps = AgentRunnerDeps(loop=loop, manager=manager, jobs=jobs, job_events=job_events)
    runner = AgentRunner(deps)

    app.state.jobs = jobs
    app.state.job_events = job_events
    app.state.manager = manager
    app.state.runner = runner

    try:
        await run_migrations()
        await init_db()
    except Exception as e:
        print(f"Warning: DB init failed ({e}). Save/load plan will be unavailable.")

    yield

    await close_db()


app = FastAPI(title="Agent Orchestrator API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


kids_service = KidsContentStrategyService()


@app.post("/api/jobs", response_model=JobCreatedResponse)
async def create_job(
    payload: JobCreate, background_tasks: BackgroundTasks
) -> JobCreatedResponse:
    job_id = str(uuid4())

    now = datetime.now(timezone.utc)
    status = JobStatus(
        id=job_id,
        status="pending",
        result=None,
        error=None,
        created_at=now,
        updated_at=now,
    )

    app.state.jobs[job_id] = status

    runner: AgentRunner = app.state.runner
    background_tasks.add_task(runner.run_job_blocking, job_id, payload.user_request)

    return JobCreatedResponse(job_id=job_id)


@app.post("/api/kids/plan", response_model=KidsContentPlanResponse)
async def create_kids_plan(payload: KidsPlanRequest) -> KidsContentPlanResponse:
    """
    Generate a kids content plan based on the given profile.
    """
    profile = KidsCenterProfile(
        location=payload.location,
        sub_niche=payload.sub_niche,  # type: ignore[arg-type]
        competition_level=payload.competition_level,  # type: ignore[arg-type]
        main_goal=payload.main_goal,  # type: ignore[arg-type]
        current_classes=payload.current_classes,
        avg_students_per_class=payload.avg_students_per_class,
        usp=payload.usp,
        pricing_level=payload.pricing_level,  # type: ignore[arg-type]
        brand_stage=payload.brand_stage,  # type: ignore[arg-type]
        tone=payload.tone,  # type: ignore[arg-type]
    )

    try:
        plan = kids_service.generate_full_plan(profile=profile)
        return KidsContentPlanResponse(**plan)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate kids content plan: {type(exc).__name__}: {exc}",
        ) from exc


@app.post("/api/kids/post/templates", response_model=KidsPostTemplatesResponse)
async def create_kids_post_templates(
    payload: KidsPostTemplatesRequest,
) -> KidsPostTemplatesResponse:
    """
    Generate 2–3 post template options (hook, main_points, cta, visual_idea, hashtags)
    for a single calendar slot. Uses existing KidsContentStrategyService.
    """
    profile = KidsCenterProfile(
        location=payload.profile.location,
        sub_niche=payload.profile.sub_niche,  # type: ignore[arg-type]
        competition_level=payload.profile.competition_level,  # type: ignore[arg-type]
        main_goal=payload.profile.main_goal,  # type: ignore[arg-type]
        current_classes=payload.profile.current_classes,
        avg_students_per_class=payload.profile.avg_students_per_class,
        usp=payload.profile.usp,
        pricing_level=payload.profile.pricing_level,  # type: ignore[arg-type]
        brand_stage=payload.profile.brand_stage,  # type: ignore[arg-type]
        tone=payload.profile.tone,  # type: ignore[arg-type]
    )
    day_entry = payload.day_entry.model_dump()

    try:
        templates = kids_service.generate_post_templates_for_slot(
            profile=profile,
            day_entry=day_entry,
            num_versions=payload.num_versions,
        )
        return KidsPostTemplatesResponse(post_templates=templates)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate post templates: {type(exc).__name__}: {exc}",
        ) from exc


@app.post("/api/kids/post/draft", response_model=KidsPostDraftResponse)
async def create_kids_post_draft(
    payload: KidsPostDraftRequest,
) -> KidsPostDraftResponse:
    """
    Generate 1–3 full Facebook post drafts for a calendar slot.
    Optionally pass a template (from post/templates) to base the copy on.
    """
    profile = KidsCenterProfile(
        location=payload.profile.location,
        sub_niche=payload.profile.sub_niche,  # type: ignore[arg-type]
        competition_level=payload.profile.competition_level,  # type: ignore[arg-type]
        main_goal=payload.profile.main_goal,  # type: ignore[arg-type]
        current_classes=payload.profile.current_classes,
        avg_students_per_class=payload.profile.avg_students_per_class,
        usp=payload.profile.usp,
        pricing_level=payload.profile.pricing_level,  # type: ignore[arg-type]
        brand_stage=payload.profile.brand_stage,  # type: ignore[arg-type]
        tone=payload.profile.tone,  # type: ignore[arg-type]
    )
    day_entry = payload.day_entry.model_dump()
    template = payload.template.model_dump() if payload.template else None

    try:
        drafts = write_drafts(
            profile=profile,
            day_entry=day_entry,
            template=template,
            num_versions=payload.num_versions,
        )
        return KidsPostDraftResponse(drafts=drafts)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate post drafts: {type(exc).__name__}: {exc}",
        ) from exc


@app.get("/api/kids/plan/export")
async def export_kids_calendar(
    location: str,
    sub_niche: str = "primary",
    competition_level: str = "medium",
    main_goal: str = "new_enrollments",
    current_classes: int = 1,
    avg_students_per_class: int = 10,
    usp: str | None = None,
    pricing_level: str = "medium",
    brand_stage: str = "growing",
    tone: str = "parent_focus",
    calendar_id: str | None = None,
) -> FileResponse:
    """
    Convenience endpoint to export a kids content calendar to a CSV file.
    """
    from tempfile import NamedTemporaryFile

    profile = KidsCenterProfile(
        location=location,
        sub_niche=sub_niche,  # type: ignore[arg-type]
        competition_level=competition_level,  # type: ignore[arg-type]
        main_goal=main_goal,  # type: ignore[arg-type]
        current_classes=current_classes,
        avg_students_per_class=avg_students_per_class,
        usp=usp or None,
        pricing_level=pricing_level,  # type: ignore[arg-type]
        brand_stage=brand_stage,  # type: ignore[arg-type]
        tone=tone,  # type: ignore[arg-type]
    )

    try:
        plan = kids_service.generate_full_plan(profile=profile)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate kids content plan: {type(exc).__name__}: {exc}",
        ) from exc

    calendars = plan.get("calendars") or []
    if not calendars:
        raise HTTPException(status_code=500, detail="No calendars generated from LLM")

    calendar = calendars[0]
    if calendar_id:
        for cal in calendars:
            if cal.get("id") == calendar_id:
                calendar = cal
                break

    tmp = NamedTemporaryFile(delete=False, suffix=".csv")
    tmp.close()

    export_calendar_to_csv(profile=profile, calendar=calendar, path=tmp.name)

    return FileResponse(
        tmp.name,
        media_type="text/csv",
        filename="kids_content_calendar.csv",
    )


@app.post("/api/kids/plan/save", response_model=KidsPlanSaveResponse)
async def save_kids_plan(payload: KidsPlanSaveRequest) -> KidsPlanSaveResponse:
    """Save a kids content plan to PostgreSQL."""
    try:
        plan_id, created_at = await save_plan(
            profile=payload.profile.model_dump(),
            plan=payload.plan.model_dump(),
            title=payload.title,
        )
        return KidsPlanSaveResponse(
            id=plan_id,
            saved_at=created_at.isoformat(),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save plan: {type(exc).__name__}: {exc}",
        ) from exc


@app.get("/api/kids/plan/saved", response_model=SavedPlanListResponse)
async def list_saved_kids_plans() -> SavedPlanListResponse:
    """List saved kids plans (id, title, created_at)."""
    try:
        items = await list_plans()
        return SavedPlanListResponse(
            items=[SavedPlanItem(**x) for x in items],
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list saved plans: {type(exc).__name__}: {exc}",
        ) from exc


@app.get("/api/kids/plan/saved/{plan_id}", response_model=SavedPlanDetailResponse)
async def get_saved_kids_plan(plan_id: str) -> SavedPlanDetailResponse:
    """Get a saved plan by id (profile + plan for restore)."""
    data = await get_plan(plan_id)
    if not data:
        raise HTTPException(status_code=404, detail="Saved plan not found")
    return SavedPlanDetailResponse(
        id=data["id"],
        title=data["title"],
        profile=KidsPlanRequest(**data["profile"]),
        plan=KidsContentPlanResponse(**data["plan"]),
        created_at=data.get("created_at"),
    )


@app.get("/api/jobs/{job_id}", response_model=JobStatus)
async def get_job(job_id: str) -> JobStatus:
    job = app.state.jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.websocket("/ws/jobs/{job_id}")
async def job_events_ws(websocket: WebSocket, job_id: str) -> None:
    manager: ConnectionManager = app.state.manager
    job_events: Dict[str, List[AgentEvent]] = app.state.job_events

    await manager.connect(job_id, websocket)

    # On initial connect, replay existing events for this job.
    for event in job_events.get(job_id, []):
        await manager.send_event(job_id, event)

    try:
        # Keep the connection open; we don't expect messages from client,
        # but we need to detect disconnects.
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(job_id, websocket)
