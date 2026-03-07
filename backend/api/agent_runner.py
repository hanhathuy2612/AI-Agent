from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Dict, List

from backend.agents.code_agent import CodeAgent
from backend.agents.critic_agent import CriticAgent
from backend.agents.planner_agent import PlannerAgent
from backend.agents.review_agent import ReviewAgent

from .models import AgentEvent, JobStatus
from .ws_manager import ConnectionManager


EventCallback = Callable[[AgentEvent], None]


@dataclass
class AgentRunnerDeps:
    loop: asyncio.AbstractEventLoop
    manager: ConnectionManager
    jobs: Dict[str, JobStatus]
    job_events: Dict[str, List[AgentEvent]]


class AgentRunner:
    """Run a single multi-agent job and emit structured events."""

    def __init__(self, deps: AgentRunnerDeps) -> None:
        self._deps = deps
        self._planner = PlannerAgent()
        self._coder = CodeAgent()
        self._reviewer = ReviewAgent()
        self._critic = CriticAgent()

    def _emit(self, event: AgentEvent) -> None:
        """Record event and dispatch it to WebSocket clients."""

        job_id = event.job_id
        self._deps.job_events.setdefault(job_id, []).append(event)

        # Schedule WebSocket broadcast safely on the main event loop.
        asyncio.run_coroutine_threadsafe(
            self._deps.manager.send_event(job_id, event),
            self._deps.loop,
        )

    def _set_status(self, job_id: str, **updates) -> None:
        status = self._deps.jobs[job_id]
        for key, value in updates.items():
            setattr(status, key, value)
        status.updated_at = datetime.now(timezone.utc)
        self._deps.jobs[job_id] = status

    def run_job_blocking(self, job_id: str, user_request: str) -> None:
        """Blocking execution of the full agent pipeline for a job."""

        now = datetime.now(timezone.utc)
        self._emit(
            AgentEvent(
                job_id=job_id,
                step="job",
                phase="started",
                message=f"Job started for request: {user_request}",
                timestamp=now,
                payload=None,
            )
        )
        self._set_status(job_id, status="running")

        artifacts: list[str] = []

        try:
            # Planner
            self._emit(
                AgentEvent(
                    job_id=job_id,
                    step="planner",
                    phase="started",
                    message="Planner started.",
                    timestamp=datetime.now(timezone.utc),
                    payload=None,
                )
            )
            tasks = self._planner.run(user_request)
            self._emit(
                AgentEvent(
                    job_id=job_id,
                    step="planner",
                    phase="finished",
                    message="Planner finished.",
                    timestamp=datetime.now(timezone.utc),
                    payload={"tasks": tasks},
                )
            )

            # Code + review loop, similar to local_agent.run_agent but with events.
            for task in tasks:
                task_type = task.get("type")
                desc = task.get("desc", "")

                if task_type == "code":
                    self._emit(
                        AgentEvent(
                            job_id=job_id,
                            step="code",
                            phase="started",
                            message=f"Code agent running for task: {desc}",
                            timestamp=datetime.now(timezone.utc),
                            payload={"task": task},
                        )
                    )
                    code = self._coder.run(desc)
                    artifacts.append(code)
                    self._emit(
                        AgentEvent(
                            job_id=job_id,
                            step="code",
                            phase="finished",
                            message="Code agent finished.",
                            timestamp=datetime.now(timezone.utc),
                            payload={"snippet": code[:2000]},
                        )
                    )

                elif task_type == "review":
                    if not artifacts:
                        continue
                    self._emit(
                        AgentEvent(
                            job_id=job_id,
                            step="review",
                            phase="started",
                            message="Review agent running.",
                            timestamp=datetime.now(timezone.utc),
                            payload={"task": task},
                        )
                    )
                    review_result = self._reviewer.run(artifacts[-1])
                    artifacts.append(review_result["feedback"])
                    self._emit(
                        AgentEvent(
                            job_id=job_id,
                            step="review",
                            phase="finished",
                            message="Review agent finished.",
                            timestamp=datetime.now(timezone.utc),
                            payload={
                                "approved": review_result["approved"],
                                "feedback": review_result["feedback"],
                            },
                        )
                    )

            # Critic (streaming)
            self._emit(
                AgentEvent(
                    job_id=job_id,
                    step="critic",
                    phase="started",
                    message="Critic agent running.",
                    timestamp=datetime.now(timezone.utc),
                    payload=None,
                )
            )

            final_parts: list[str] = []
            for chunk in self._critic.run_stream(artifacts):
                final_parts.append(chunk)
                self._emit(
                    AgentEvent(
                        job_id=job_id,
                        step="critic",
                        phase="log",
                        message=chunk,
                        timestamp=datetime.now(timezone.utc),
                        payload=None,
                    )
                )

            final = "".join(final_parts)
            if final:
                self._critic.persist_final(final)

            self._emit(
                AgentEvent(
                    job_id=job_id,
                    step="critic",
                    phase="finished",
                    message="Critic agent finished.",
                    timestamp=datetime.now(timezone.utc),
                    payload={"result_snippet": final[:2000]},
                )
            )

            self._set_status(job_id, status="done", result=final or None, error=None)
            self._emit(
                AgentEvent(
                    job_id=job_id,
                    step="job",
                    phase="finished",
                    message="Job finished successfully.",
                    timestamp=datetime.now(timezone.utc),
                    payload=None,
                )
            )

        except Exception as exc:  # noqa: BLE001
            msg = f"{type(exc).__name__}: {exc}"
            self._set_status(job_id, status="error", error=msg)
            self._emit(
                AgentEvent(
                    job_id=job_id,
                    step="job",
                    phase="error",
                    message=msg,
                    timestamp=datetime.now(timezone.utc),
                    payload=None,
                )
            )
