"""Time capsule schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import StringConstraints

from app.models.base import EverPagesBaseModel
from app.schemas.common import PaginationMeta

CapsuleContent = Annotated[str, StringConstraints(min_length=1, max_length=20_000)]


class CapsuleCreate(EverPagesBaseModel):
    diary_id: str
    title: Annotated[str, StringConstraints(min_length=1, max_length=120)]
    content: CapsuleContent
    unlock_at: datetime


class CapsulePublic(EverPagesBaseModel):
    id: str
    diary_id: str
    title: str
    unlock_at: datetime
    is_locked: bool
    # Only present when the capsule is open and the owner reads it.
    content: str | None = None
    created_at: datetime


class CapsuleListResponse(EverPagesBaseModel):
    data: list[CapsulePublic]
    meta: PaginationMeta
