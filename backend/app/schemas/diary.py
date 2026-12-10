"""Diary request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import StringConstraints

from app.models.base import EverPagesBaseModel
from app.models.enums import DiaryStatus, Privacy
from app.schemas.common import PaginationMeta

Title = Annotated[str, StringConstraints(min_length=1, max_length=120)]
Description = Annotated[str, StringConstraints(max_length=1000)]
CoverTheme = Annotated[str, StringConstraints(min_length=1, max_length=40)]


class DiaryCreate(EverPagesBaseModel):
    title: Title
    description: Description | None = None
    cover_theme: CoverTheme = "parchment"
    privacy: Privacy = Privacy.PRIVATE


class DiaryUpdate(EverPagesBaseModel):
    title: Title | None = None
    description: Description | None = None
    cover_theme: CoverTheme | None = None
    privacy: Privacy | None = None
    status: DiaryStatus | None = None


class DiaryPublic(EverPagesBaseModel):
    id: str
    owner_id: str
    title: str
    slug: str
    description: str | None = None
    cover_theme: str
    privacy: Privacy
    status: DiaryStatus
    contribution_count: int
    created_at: datetime
    updated_at: datetime


class DiaryListResponse(EverPagesBaseModel):
    data: list[DiaryPublic]
    meta: PaginationMeta
