"""Diary request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import StringConstraints, Field, model_validator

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
    allow_anonymous: bool = True
    show_entries_publicly: bool = False
    moderation_enabled: bool = False


class DiaryUpdate(EverPagesBaseModel):
    title: Title | None = None
    description: Description | None = None
    cover_theme: CoverTheme | None = None
    privacy: Privacy | None = None
    status: DiaryStatus | None = None
    allow_anonymous: bool | None = None
    show_entries_publicly: bool | None = None
    moderation_enabled: bool | None = None
    # Write-only: an empty string removes the password, null means "unchanged".
    password: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _password_long_enough(self) -> "DiaryUpdate":
        if self.password is not None and 0 < len(self.password) < 8:
            raise ValueError("A diary password needs at least 8 characters.")
        return self


class DiaryPublic(EverPagesBaseModel):
    id: str
    owner_id: str
    title: str
    slug: str
    description: str | None = None
    cover_theme: str
    privacy: Privacy
    status: DiaryStatus
    allow_anonymous: bool = True
    requires_password: bool = False
    show_entries_publicly: bool = False
    moderation_enabled: bool = False
    contribution_count: int
    created_at: datetime
    updated_at: datetime


class DiaryListResponse(EverPagesBaseModel):
    data: list[DiaryPublic]
    meta: PaginationMeta
