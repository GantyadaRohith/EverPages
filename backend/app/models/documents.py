"""Pydantic document models for each collection.

These models describe storage shape. API request/response models live in
``app.schemas`` so the wire format can evolve independently.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import EmailStr, Field, field_validator

from app.models.base import PyObjectId, TimestampedDocument, ensure_utc, utc_now
from app.models.enums import (
    ContributionStatus,
    DiaryStatus,
    EntryType,
    LetterStatus,
    MediaType,
    NotificationType,
    Privacy,
    ReportStatus,
    ReportTarget,
    TokenPurpose,
)

MAX_MEDIA_PER_CONTRIBUTION = 10


class User(TimestampedDocument):
    email: EmailStr
    username: str = Field(min_length=3, max_length=32)
    display_name: str = Field(min_length=1, max_length=60)
    password_hash: str
    avatar_url: str | None = None
    bio: str | None = Field(default=None, max_length=280)
    timezone: str = "UTC"
    is_verified: bool = False
    is_active: bool = True
    last_login_at: datetime | None = None

    @field_validator("email")
    @classmethod
    def _normalise_email(cls, value: str) -> str:
        """Store emails lower-cased so the unique index is case-insensitive."""
        return str(value).strip().lower()

    @field_validator("username")
    @classmethod
    def _normalise_username(cls, value: str) -> str:
        return value.strip().lower()


class Diary(TimestampedDocument):
    owner_id: PyObjectId
    title: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=140)
    description: str | None = Field(default=None, max_length=1000)
    cover_theme: str = "parchment"
    privacy: Privacy = Privacy.PRIVATE
    status: DiaryStatus = DiaryStatus.DRAFT
    contribution_count: int = 0


class Contribution(TimestampedDocument):
    diary_id: PyObjectId
    author_id: PyObjectId | None = None
    author_name: str = Field(min_length=1, max_length=60)
    entry_type: EntryType = EntryType.MEMORY
    title: str | None = Field(default=None, max_length=120)
    content: str = Field(min_length=1, max_length=10_000)
    media_ids: list[PyObjectId] = Field(default_factory=list, max_length=MAX_MEDIA_PER_CONTRIBUTION)
    status: ContributionStatus = ContributionStatus.PUBLISHED


class MediaAsset(TimestampedDocument):
    owner_id: PyObjectId
    diary_id: PyObjectId | None = None
    contribution_id: PyObjectId | None = None
    media_type: MediaType
    storage_key: str
    mime_type: str
    size_bytes: int = Field(ge=0)
    width: int | None = None
    height: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class TimeCapsule(TimestampedDocument):
    owner_id: PyObjectId
    diary_id: PyObjectId
    title: str = Field(min_length=1, max_length=120)
    # Sealed text: never returned before `unlock_at`.
    content: str = Field(min_length=1, max_length=20_000)
    unlock_at: datetime
    is_unlocked: bool = False

    def model_post_init(self, __context: Any) -> None:  # noqa: D401
        self.unlock_at = ensure_utc(self.unlock_at)


class FutureLetter(TimestampedDocument):
    author_id: PyObjectId
    diary_id: PyObjectId | None = None
    recipient_email: EmailStr
    subject: str = Field(min_length=1, max_length=160)
    body: str = Field(min_length=1, max_length=20_000)
    deliver_at: datetime
    status: LetterStatus = LetterStatus.SCHEDULED
    delivered_at: datetime | None = None
    last_error: str | None = None

    def model_post_init(self, __context: Any) -> None:
        self.deliver_at = ensure_utc(self.deliver_at)


class Notification(TimestampedDocument):
    user_id: PyObjectId
    type: NotificationType = NotificationType.SYSTEM
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(default="", max_length=1000)
    link: str | None = None
    read_at: datetime | None = None


class Report(TimestampedDocument):
    reporter_id: PyObjectId
    target_type: ReportTarget
    target_id: PyObjectId
    reason: str = Field(min_length=1, max_length=60)
    details: str | None = Field(default=None, max_length=2000)
    status: ReportStatus = ReportStatus.OPEN
    resolved_by: PyObjectId | None = None


class Session(TimestampedDocument):
    token_hash: str
    user_id: PyObjectId
    user_agent: str | None = None
    ip_address: str | None = None
    last_seen_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime

    def model_post_init(self, __context: Any) -> None:
        self.expires_at = ensure_utc(self.expires_at)


class VerificationToken(TimestampedDocument):
    token_hash: str
    user_id: PyObjectId
    purpose: TokenPurpose
    expires_at: datetime
    used_at: datetime | None = None

    def model_post_init(self, __context: Any) -> None:
        self.expires_at = ensure_utc(self.expires_at)
