"""
PostgreSQL connection and helpers for saving/loading kids content plans.
Uses asyncpg. Set DATABASE_URL env var (e.g. postgresql://user:pass@localhost:5432/ai_agent).
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

import asyncpg

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/ai_agent",
)

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS saved_kids_plans (
    id UUID PRIMARY KEY,
    title VARCHAR(255),
    profile JSONB NOT NULL,
    plan JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


def get_pool() -> Optional[asyncpg.Pool]:
    """Return the app's connection pool. Must be set after init_db()."""
    return getattr(get_pool, "_pool", None)


async def init_db() -> asyncpg.Pool:
    """Create pool and saved_kids_plans table. Call once at startup."""
    pool = await asyncpg.create_pool(
        DATABASE_URL,
        min_size=1,
        max_size=5,
        command_timeout=60,
    )
    get_pool._pool = pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        await conn.execute(CREATE_TABLE_SQL)
    return pool


async def close_db() -> None:
    """Close the pool. Call on shutdown."""
    pool = getattr(get_pool, "_pool", None)
    if pool:
        await pool.close()
        setattr(get_pool, "_pool", None)


async def save_plan(
    profile: Dict[str, Any],
    plan: Dict[str, Any],
    title: Optional[str] = None,
) -> tuple[str, datetime]:
    """Insert a kids plan. Returns (id, created_at)."""
    plan_id = str(uuid4())
    now = datetime.now(timezone.utc)
    pool = get_pool()
    if not pool:
        raise RuntimeError("Database pool not initialized")
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO saved_kids_plans (id, title, profile, plan, created_at)
            VALUES ($1, $2, $3, $4, $5)
            """,
            plan_id,
            title or f"Kế hoạch {now.strftime('%d/%m/%Y %H:%M')}",
            json.dumps(profile),
            json.dumps(plan),
            now,
        )
    return plan_id, now


async def list_plans() -> List[Dict[str, Any]]:
    """Return list of saved plans: [{ id, title, created_at }, ...]."""
    pool = get_pool()
    if not pool:
        return []
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT id, title, created_at
            FROM saved_kids_plans
            ORDER BY created_at DESC
            LIMIT 100
            """
        )
    return [
        {
            "id": str(r["id"]),
            "title": r["title"] or "",
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
        }
        for r in rows
    ]


async def get_plan(plan_id: str) -> Optional[Dict[str, Any]]:
    """Return full saved plan { profile, plan, title, created_at } or None."""
    pool = get_pool()
    if not pool:
        return None
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT id, title, profile, plan, created_at
            FROM saved_kids_plans
            WHERE id = $1
            """,
            plan_id,
        )
    if not row:
        return None
    profile = row["profile"]
    plan_val = row["plan"]
    return {
        "id": str(row["id"]),
        "title": row["title"] or "",
        "profile": profile if isinstance(profile, dict) else json.loads(profile),
        "plan": plan_val if isinstance(plan_val, dict) else json.loads(plan_val),
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
    }
