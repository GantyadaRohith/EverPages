"""API v1 aggregate router."""

from fastapi import APIRouter

from app.api.v1 import (
    auth,
    capsules,
    diaries,
    health,
    internal,
    letters,
    notifications,
    public,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(diaries.router)
api_v1_router.include_router(capsules.router)
api_v1_router.include_router(letters.router)
api_v1_router.include_router(notifications.router)
api_v1_router.include_router(public.router)
api_v1_router.include_router(internal.router)
