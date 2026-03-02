from __future__ import annotations

import asyncio
from collections import defaultdict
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

from .agent_runner import AgentRunner, AgentRunnerDeps
from .models import AgentEvent, JobCreate, JobCreatedResponse, JobStatus
from .ws_manager import ConnectionManager


app = FastAPI(title="Agent Orchestrator API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup() -> None:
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
