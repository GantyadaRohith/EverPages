"""Contribution request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.models.base import EverPagesBaseModel
from app.models.enums import ContributionStatus, EntryType
from app.schemas.common import PaginationMeta

Content = Annotated[str, StringConstraints(min_length=1, max_length=10_000)]
AuthorName = Annotated[str, StringConstraints(min_length=1, max_length=60)]
EntryTitle = Annotated[str, StringConstraints(max_length=120)]


class ContributionCreate(EverPagesBaseModel):
    content: Content
    entry_type: EntryType = EntryType.MEMORY
    title: EntryTitle | None = None
    author_name: AuthorName | None = None


class ContributionUpdate(EverPagesBaseModel):
    content: Content | None = None
    title: EntryTitle | None = None
    entry_type: EntryType | None = None


class ContributionStatusUpdate(EverPagesBaseModel):
    status: ContributionStatus


class ContributionPublic(EverPagesBaseModel):
    id: str
    diary_id: str
    author_id: str | None = None
    author_name: str
    entry_type: EntryType
    title: str | None = None
    content: str
    status: ContributionStatus
    media_ids: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ContributionListResponse(EverPagesBaseModel):
    data: list[ContributionPublic]
    meta: PaginationMeta
