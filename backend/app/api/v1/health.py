"""Health endpoints. These report real state only."""

from __future__ import annotations

from fastapi import APIRouter, Response, status

from app.api.deps import DatabaseManagerDep
from app.schemas.common import DatabaseHealthResponse, HealthResponse, ErrorResponse
from app.services.health_service import application_health, database_health

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Application liveness",
    description="Returns service metadata. Does not require a database connection.",
)
async def health() -> HealthResponse:
    return application_health()


@router.get(
    "/health/database",
    response_model=DatabaseHealthResponse,
    responses={503: {"model": ErrorResponse, "description": "Database unavailable"}},
    summary="Database readiness",
    description=(
        "Runs a real MongoDB `ping` and reports measured latency. "
        "Returns HTTP 503 when the database is not reachable."
    ),
)
async def database_healthcheck(
    manager: DatabaseManagerDep, response: Response
) -> DatabaseHealthResponse:
    result = await database_health(manager)
    if not result.connected:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
