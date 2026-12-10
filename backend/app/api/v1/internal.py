"""Secret-protected operational endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Header, Request

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ServiceUnavailableError
from app.core.security import constant_time_compare
from app.scheduler import build_delivery_service
from app.schemas.public import SchedulerRunResponse

router = APIRouter(prefix="/internal", tags=["Internal"])


@router.post(
    "/run-scheduler",
    response_model=SchedulerRunResponse,
    summary="Run one scheduler pass (secret protected)",
)
async def run_scheduler(
    request: Request,
    x_scheduler_token: str | None = Header(default=None, alias="X-Scheduler-Token"),
) -> SchedulerRunResponse:
    """Alternative to the Render cron job, for GitHub Actions and uptime pings."""
    expected = settings.scheduler_token
    if not expected:
        raise ServiceUnavailableError("The scheduler trigger is not configured.")
    if not x_scheduler_token or not constant_time_compare(x_scheduler_token, expected):
        raise AuthenticationError("The scheduler token is not valid.")

    manager = getattr(request.app.state, "db_manager", None)
    if manager is None:
        raise ServiceUnavailableError("The database manager is not ready.")

    service = build_delivery_service(manager, settings)
    report = await service.run_once()
    data = report.as_dict()
    return SchedulerRunResponse(
        letters_sent=int(data.get("letters_sent", 0)),
        letters_failed=int(data.get("letters_failed", 0)),
        letters_skipped=int(data.get("letters_skipped", 0)),
        capsules_unlocked=int(data.get("capsules_unlocked", 0)),
    )
