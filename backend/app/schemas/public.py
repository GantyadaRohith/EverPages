"""Wire models for the public guest flow."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.models.base import EverPagesBaseModel
from app.models.enums import Relationship
from app.schemas.common import PaginationMeta

ContributorName = Annotated[str, StringConstraints(max_length=80)]
MessageTitle = Annotated[str, StringConstraints(max_length=120)]
MessageContent = Annotated[str, StringConstraints(min_length=1, max_length=5_000)]
Signature = Annotated[str, StringConstraints(max_length=80)]


class PublicDiaryInfo(EverPagesBaseModel):
    """Only what a guest needs to open the book and write."""

    title: str
    owner_display_name: str
    introduction: str | None = None
    cover_theme: str
    allow_anonymous: bool
    requires_password: bool
    show_entries_publicly: bool
    moderation_enabled: bool
    form_token: str


class DiaryUnlockRequest(EverPagesBaseModel):
    password: Annotated[str, StringConstraints(min_length=1, max_length=200)]


class PublicContributionSubmit(EverPagesBaseModel):
    contributor_name: ContributorName | None = None
    relationship: Relationship = Relationship.FRIEND
    message_title: MessageTitle | None = None
    message_content: MessageContent
    signature: Signature | None = None
    associated_memory_date: datetime | None = None
    displayed_anonymously: bool = False
    unlock_at: datetime | None = None

    # Anti-abuse fields.
    website: Annotated[str, StringConstraints(max_length=200)] | None = None
    form_token: Annotated[str, StringConstraints(min_length=1, max_length=500)]
    turnstile_token: Annotated[str, StringConstraints(max_length=2_000)] | None = None


class PublicContributionResponse(EverPagesBaseModel):
    status: Literal["received"] = "received"
    pending_approval: bool = False


class PublicEntry(EverPagesBaseModel):
    """An approved, open entry. No internal ids and no account metadata."""

    contributor_name: str | None = None
    relationship: Relationship
    message_title: str | None = None
    message_content: str
    signature: str | None = None
    associated_memory_date: datetime | None = None
    created_at: datetime


class PublicEntryListResponse(EverPagesBaseModel):
    data: list[PublicEntry]
    meta: PaginationMeta


class PublicDiaryLocked(EverPagesBaseModel):
    """Body used when a diary needs its password."""

    title: str
    requires_password: bool = True


class SchedulerRunResponse(EverPagesBaseModel):
    letters_sent: int
    letters_failed: int
    letters_skipped: int
    capsules_unlocked: int
