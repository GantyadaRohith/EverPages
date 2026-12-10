"""Shared document enums."""

from enum import StrEnum


class Privacy(StrEnum):
    PRIVATE = "private"
    UNLISTED = "unlisted"
    PUBLIC = "public"


class DiaryStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


class ContributionStatus(StrEnum):
    PENDING = "pending"
    PUBLISHED = "published"
    HIDDEN = "hidden"
    REMOVED = "removed"


class Relationship(StrEnum):
    FRIEND = "friend"
    BEST_FRIEND = "best_friend"
    CLASSMATE = "classmate"
    FAMILY = "family"
    COLLEAGUE = "colleague"
    SOMEONE_SPECIAL = "someone_special"
    OTHER = "other"


class EntryType(StrEnum):
    NOTE = "note"
    MEMORY = "memory"
    COMPLIMENT = "compliment"
    WISH = "wish"


class MediaType(StrEnum):
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    DOCUMENT = "document"


class LetterStatus(StrEnum):
    SCHEDULED = "scheduled"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    FAILED = "failed"


class NotificationType(StrEnum):
    CONTRIBUTION = "contribution"
    CAPSULE = "capsule"
    LETTER = "letter"
    SYSTEM = "system"


class ReportStatus(StrEnum):
    OPEN = "open"
    REVIEWING = "reviewing"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class ReportTarget(StrEnum):
    CONTRIBUTION = "contribution"
    MEDIA = "media"
    USER = "user"
    DIARY = "diary"


class TokenPurpose(StrEnum):
    EMAIL_VERIFICATION = "email_verification"
    PASSWORD_RESET = "password_reset"
