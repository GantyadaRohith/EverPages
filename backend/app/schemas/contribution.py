"""Contribution request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.models.base import EverPagesBaseModel
from app.models.enums import ContributionStatus, EntryType, Relationship
from app.schemas.common import PaginationMeta


class ContributionCreate(EverPagesBaseModel):
    """Legacy signed-in submission model, kept for API compatibility docs."""

    content: Annotated[str, StringConstraints(min_length=1, max_length=5_000)]
    entry_type: EntryType = EntryType.MEMORY
    title: Annotated[str, StringConstraints(max_length=120)] | None = None
    author_name: Annotated[str, StringConstraints(max_length=80)] | None = None


class ContributionStatusUpdate(EverPagesBaseModel):
    status: ContributionStatus


class ContributionFlagsUpdate(EverPagesBaseModel):
    """Owner-only management flags. Every field is optional."""

    is_favourite: bool | None = None
    is_read: bool | None = None
    is_archived: bool | None = None
    is_approved: bool | None = None


class ContributionPublic(EverPagesBaseModel):
    """Owner-facing entry. Sealed entries carry no content fields."""

    id: str
    diary_id: str
    author_name: str | None = None
    relationship: Relationship
    signature: str | None = None
    associated_memory_date: datetime | None = None
    displayed_anonymously: bool = False
    entry_type: EntryType
    title: str | None = None
    content: str | None = None
    sealed: bool = False
    unlock_at: datetime | None = None
    is_favourite: bool = False
    is_read: bool = False
    is_archived: bool = False
    is_approved: bool = True
    status: ContributionStatus
    media_ids: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ContributionListResponse(EverPagesBaseModel):
    data: list[ContributionPublic]
    meta: PaginationMeta
