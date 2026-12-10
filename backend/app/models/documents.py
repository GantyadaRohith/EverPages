"""Pydantic document models for each collection.

These models describe storage shape. API request/response models live in
``app.schemas`` so the wire format can evolve independently.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import EmailStr, Field, field_validator, model_validator

from app.models.base import PyObjectId, TimestampedDocument, ensure_utc, utc_now
from app.models.enums import (
    ContributionStatus,
    DiaryStatus,
    EntryType,
    LetterStatus,
    MediaType,
    NotificationType,
    Privacy,
    Relationship,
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
    allow_anonymous: bool = True
    requires_password: bool = False
    # Argon2id hash. Never part of a response model.
    password_hash: str | None = None
    show_entries_publicly: bool = False
    moderation_enabled: bool = False
    contribution_count: int = 0


class Contribution(TimestampedDocument):
    diary_id: PyObjectId
    # Legacy link for entries written before the guest flow. Guests never set it.
    author_id: PyObjectId | None = None
    # Null for anonymous entries: the name is not stored at all.
    author_name: str | None = Field(default=None, max_length=80)
    relationship: Relationship = Relationship.OTHER
    signature: str | None = Field(default=None, max_length=80)
    associated_memory_date: datetime | None = None
    displayed_anonymously: bool = False
    unlock_at: datetime | None = None
    is_favourite: bool = False
    is_read: bool = False
    is_archived: bool = False
    is_approved: bool = True
    entry_type: EntryType = EntryType.MEMORY
    title: str | None = Field(default=None, max_length=120)
    content: str = Field(min_length=1, max_length=10_000)
    media_ids: list[PyObjectId] = Field(default_factory=list, max_length=MAX_MEDIA_PER_CONTRIBUTION)
    status: ContributionStatus = ContributionStatus.PUBLISHED

    def model_post_init(self, __context: Any) -> None:
        if self.unlock_at is not None:
            self.unlock_at = ensure_utc(self.unlock_at)
        if self.associated_memory_date is not None:
            self.associated_memory_date = ensure_utc(self.associated_memory_date)


class ContributionMeta(TimestampedDocument):
    """Separated abuse metadata. Never exposed through any API response."""

    contribution_id: PyObjectId
    ip_hmac: str
    user_agent_hmac: str
    content_hash: str


class RateLimitRecord(TimestampedDocument):
    """One fixed-window counter bucket."""

    key: str
    window_start: datetime
    count: int = 0
    expires_at: datetime

    def model_post_init(self, __context: Any) -> None:
        self.window_start = ensure_utc(self.window_start)
        self.expires_at = ensure_utc(self.expires_at)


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
    # Sealed text: never returned before `unlock_at`. Old rows keep plaintext
    # here; new rows store only `content_ciphertext`.
    content: str | None = Field(default=None, min_length=1, max_length=20_000)
    content_ciphertext: str | None = Field(default=None, max_length=120_000)
    unlock_at: datetime
    is_unlocked: bool = False

    def model_post_init(self, __context: Any) -> None:  # noqa: D401
        self.unlock_at = ensure_utc(self.unlock_at)

    @model_validator(mode="after")
    def _content_present(self) -> "TimeCapsule":
        if not self.content and not self.content_ciphertext:
            raise ValueError("A capsule needs content or content_ciphertext.")
        return self


class FutureLetter(TimestampedDocument):
    author_id: PyObjectId
    diary_id: PyObjectId | None = None
    recipient_email: EmailStr
    # Old rows keep plaintext; new rows store only the ciphertext fields.
    subject: str | None = Field(default=None, min_length=1, max_length=160)
    body: str | None = Field(default=None, min_length=1, max_length=20_000)
    subject_ciphertext: str | None = Field(default=None, max_length=2_000)
    body_ciphertext: str | None = Field(default=None, max_length=120_000)
    deliver_at: datetime
    status: LetterStatus = LetterStatus.SCHEDULED
    delivered_at: datetime | None = None
    last_error: str | None = None

    def model_post_init(self, __context: Any) -> None:
        self.deliver_at = ensure_utc(self.deliver_at)

    @model_validator(mode="after")
    def _text_present(self) -> "FutureLetter":
        if not self.subject and not self.subject_ciphertext:
            raise ValueError("A letter needs subject or subject_ciphertext.")
        if not self.body and not self.body_ciphertext:
            raise ValueError("A letter needs body or body_ciphertext.")
        return self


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
