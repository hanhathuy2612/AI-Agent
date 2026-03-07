"""
Changelog migration cho PostgreSQL (thay Flyway, dùng Python + asyncpg).
Quét thư mục migrations/, chạy các file V{n}__mô_tả.sql chưa áp dụng, ghi vào bảng schema_version.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import asyncpg

# Cùng DATABASE_URL với backend/db.py
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/ai_agent",
)

# Thư mục chứa file migration (V1__name.sql, V2__name.sql, ...)
MIGRATIONS_DIR = Path(__file__).resolve().parent / "postgres" / "migrations"

CREATE_SCHEMA_VERSION_SQL = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    description VARCHAR(255) NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

# Pattern: V{số}__mô_tả.sql
MIGRATION_PATTERN = re.compile(r"^V(\d+)__(.+)\.sql$", re.IGNORECASE)


def _list_migrations() -> list[tuple[int, str, Path]]:
    """Trả về [(version, description, path), ...] đã sắp xếp theo version."""
    if not MIGRATIONS_DIR.is_dir():
        return []
    out: list[tuple[int, str, Path]] = []
    for f in MIGRATIONS_DIR.iterdir():
        if not f.is_file() or f.suffix.lower() != ".sql":
            continue
        m = MIGRATION_PATTERN.match(f.name)
        if m:
            out.append((int(m.group(1)), m.group(2).strip(), f))
    out.sort(key=lambda x: x[0])
    return out


async def run_migrations(url: str | None = None) -> list[str]:
    """
    Connect to DB, create schema_version table if not exists, run migrations in order.
    Return list of versions applied in this run.
    """
    conn_url = url or DATABASE_URL
    applied_this_run: list[str] = []

    conn = await asyncpg.connect(conn_url)
    try:
        await conn.execute(CREATE_SCHEMA_VERSION_SQL)
        rows = await conn.fetch("SELECT version FROM schema_version ORDER BY version")
        applied_versions = {r["version"] for r in rows}

        for version, description, path in _list_migrations():
            if version in applied_versions:
                continue
            sql = path.read_text(encoding="utf-8", errors="replace").strip()
            if not sql:
                continue
            await conn.execute(sql)
            await conn.execute(
                "INSERT INTO schema_version (version, description) VALUES ($1, $2)",
                version,
                description,
            )
            applied_versions.add(version)
            applied_this_run.append(f"V{version}__{description}")

    finally:
        await conn.close()

    return applied_this_run


def _main_sync() -> None:
    """CLI: python -m backend.db_migrate"""
    import asyncio

    async def _run() -> None:
        try:
            applied = await run_migrations()
            if applied:
                print("Applied migrations:", ", ".join(applied))
            else:
                print("No new migrations to apply.")
        except Exception as e:
            print("Migration failed:", e)
            raise

    asyncio.run(_run())


if __name__ == "__main__":
    _main_sync()
