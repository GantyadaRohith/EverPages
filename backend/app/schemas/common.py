"""Shared API response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, Field

from app.models.base import EverPagesBaseModel, utc_now

T = TypeVar("T")


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded", "error"] = "ok"
    service: str
    version: str
    environment: str
    timestamp: datetime = Field(default_factory=utc_now)


class DatabaseHealthResponse(BaseModel):
    status: Literal["ok", "degraded", "error"]
    database: str
    connected: bool
    latency_ms: float | None = None
    error: str | None = None
    timestamp: datetime = Field(default_factory=utc_now)


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    success: Literal[False] = False
    error: ErrorDetail
    request_id: str | None = None


class SuccessResponse(EverPagesBaseModel, Generic[T]):
    success: Literal[True] = True
    data: T


class PaginationMeta(BaseModel):
    page: int = 1
    per_page: int = 20
    total: int = 0
    has_more: bool = False


class PaginatedResponse(EverPagesBaseModel, Generic[T]):
    success: Literal[True] = True
    data: list[T]
    meta: PaginationMeta
