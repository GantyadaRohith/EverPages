"""Health checks backed by real database state."""

from __future__ import annotations

import time

from app.core.config import settings
from app.database.manager import DatabaseManager
from app.schemas.common import DatabaseHealthResponse, HealthResponse


def application_health() -> HealthResponse:
    """Basic liveness payload. It does not depend on MongoDB."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
    )


async def database_health(manager: DatabaseManager) -> DatabaseHealthResponse:
    """Run a real ``ping`` and report the measured latency.

    Returns ``connected=False`` when the database is unreachable; the
    route maps that to HTTP 503. No success is ever fabricated.
    """
    started = time.perf_counter()
    state = await manager.health()
    latency_ms = round((time.perf_counter() - started) * 1000, 2) if state["connected"] else None

    return DatabaseHealthResponse(
        status="ok" if state["connected"] else "error",
        database=state.get("database", settings.mongodb_db_name),
        connected=state["connected"],
        latency_ms=latency_ms,
        error=state.get("error"),
    )
