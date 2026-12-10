"""MongoDB collection names and document field definitions."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class CollectionName(StrEnum):
    """Canonical collection names. Never hard-code these elsewhere."""

    USERS = "users"
    DIARIES = "diaries"
    CONTRIBUTIONS = "contributions"
    MEDIA = "media"
    TIME_CAPSULES = "time_capsules"
    FUTURE_LETTERS = "future_letters"
    NOTIFICATIONS = "notifications"
    REPORTS = "reports"
    SESSIONS = "sessions"
    VERIFICATION_TOKENS = "verification_tokens"
    RATE_LIMITS = "rate_limits"
    CONTRIBUTION_META = "contribution_meta"


@dataclass(frozen=True, slots=True)
class CollectionSpec:
    """Documentation-level description of a collection's shape."""

    name: CollectionName
    purpose: str
    fields: dict[str, str] = field(default_factory=dict)


COLLECTION_SPECS: dict[CollectionName, CollectionSpec] = {
    CollectionName.USERS: CollectionSpec(
        name=CollectionName.USERS,
        purpose="Registered account owners.",
        fields={
            "email": "unique, lower-cased login address",
            "username": "unique, lower-cased display handle",
            "display_name": "free text shown in the UI",
            "password_hash": "Argon2id hash, never the raw password",
            "avatar_url": "optional profile image URL",
            "bio": "short personal description",
            "timezone": "IANA timezone name for delivery scheduling",
            "is_verified": "email verification state",
            "is_active": "soft disable flag",
            "created_at": "UTC timestamp",
            "updated_at": "UTC timestamp",
            "last_login_at": "UTC timestamp",
        },
    ),
    CollectionName.DIARIES: CollectionSpec(
        name=CollectionName.DIARIES,
        purpose="A person's slam book / memory book. Contributions live in their own collection.",
        fields={
            "owner_id": "ObjectId -> users._id",
            "title": "diary title",
            "slug": "unique public slug",
            "description": "intro text",
            "cover_theme": "design theme key",
            "privacy": "private | unlisted | public",
            "status": "draft | active | archived",
            "allow_anonymous": "accept entries without a name",
            "requires_password": "guest access needs the diary password",
            "password_hash": "optional Argon2id hash of the guest password",
            "show_entries_publicly": "visitors may read approved entries",
            "moderation_enabled": "new guest entries wait for owner approval",
            "contribution_count": "denormalised counter (source of truth is contributions)",
            "created_at": "UTC timestamp",
            "updated_at": "UTC timestamp",
        },
    ),
    CollectionName.CONTRIBUTIONS: CollectionSpec(
        name=CollectionName.CONTRIBUTIONS,
        purpose="One diary entry written by a friend. Unbounded, referenced (never embedded).",
        fields={
            "diary_id": "ObjectId -> diaries._id",
            "author_id": "legacy ObjectId -> users._id (unused for guests)",
            "author_name": "display name, null for anonymous entries",
            "relationship": "friend | best_friend | classmate | family | colleague | someone_special | other",
            "signature": "optional short sign-off, null for anonymous entries",
            "associated_memory_date": "optional date the memory happened",
            "displayed_anonymously": "true when no name or signature is stored",
            "unlock_at": "sealed until this UTC timestamp (null when open)",
            "is_favourite": "owner flag",
            "is_read": "owner flag",
            "is_archived": "owner flag",
            "is_approved": "false while waiting for moderation",
            "entry_type": "note | memory | compliment | wish",
            "title": "optional short heading",
            "content": "the memory text",
            "media_ids": "bounded list of ObjectId -> media._id (<= 10)",
            "status": "pending | published | hidden | removed",
            "created_at": "UTC timestamp",
            "updated_at": "UTC timestamp",
        },
    ),
    CollectionName.MEDIA: CollectionSpec(
        name=CollectionName.MEDIA,
        purpose="Metadata for uploaded images/audio/video. Binary data lives in object storage.",
        fields={
            "owner_id": "ObjectId -> users._id",
            "diary_id": "optional ObjectId -> diaries._id",
            "contribution_id": "optional ObjectId -> contributions._id",
            "media_type": "image | audio | video | document",
            "storage_key": "object storage key, unique",
            "mime_type": "validated content type",
            "size_bytes": "validated size",
            "width": "optional pixel width",
            "height": "optional pixel height",
            "created_at": "UTC timestamp",
        },
    ),
    CollectionName.TIME_CAPSULES: CollectionSpec(
        name=CollectionName.TIME_CAPSULES,
        purpose="A diary locked until a future unlock date.",
        fields={
            "owner_id": "ObjectId -> users._id",
            "diary_id": "ObjectId -> diaries._id",
            "title": "capsule title",
            "content": "legacy plaintext until the migration runs (null afterwards)",
            "content_ciphertext": "AES-256-GCM envelope bound to this document and field",
            "unlock_at": "UTC timestamp when the capsule opens",
            "is_unlocked": "denormalised state flag",
            "created_at": "UTC timestamp",
        },
    ),
    CollectionName.FUTURE_LETTERS: CollectionSpec(
        name=CollectionName.FUTURE_LETTERS,
        purpose="A letter addressed to someone, delivered at a future date.",
        fields={
            "author_id": "ObjectId -> users._id",
            "diary_id": "optional ObjectId -> diaries._id",
            "recipient_email": "delivery address",
            "subject": "legacy plaintext subject until the migration runs",
            "body": "legacy plaintext body until the migration runs",
            "subject_ciphertext": "AES-256-GCM envelope bound to this document and field",
            "body_ciphertext": "AES-256-GCM envelope bound to this document and field",
            "deliver_at": "UTC timestamp for delivery",
            "status": "scheduled | delivered | cancelled | failed",
            "created_at": "UTC timestamp",
        },
    ),
    CollectionName.NOTIFICATIONS: CollectionSpec(
        name=CollectionName.NOTIFICATIONS,
        purpose="Per-user in-app notifications.",
        fields={
            "user_id": "ObjectId -> users._id",
            "type": "contribution | capsule | letter | system",
            "title": "notification title",
            "body": "notification text",
            "link": "optional in-app route",
            "read_at": "UTC timestamp or null",
            "created_at": "UTC timestamp (TTL)",
        },
    ),
    CollectionName.REPORTS: CollectionSpec(
        name=CollectionName.REPORTS,
        purpose="Abuse reports against a contribution, media item or user.",
        fields={
            "reporter_id": "ObjectId -> users._id",
            "target_type": "contribution | media | user | diary",
            "target_id": "ObjectId of the reported document",
            "reason": "spam | harassment | private_information | other",
            "details": "free text",
            "status": "open | reviewing | resolved | dismissed",
            "resolved_by": "optional ObjectId -> users._id",
            "created_at": "UTC timestamp",
            "updated_at": "UTC timestamp",
        },
    ),
    CollectionName.SESSIONS: CollectionSpec(
        name=CollectionName.SESSIONS,
        purpose="Server-side sessions backing the HTTP-only cookie.",
        fields={
            "token_hash": "unique SHA-256 of the cookie token",
            "user_id": "ObjectId -> users._id",
            "user_agent": "client hint",
            "ip_address": "client hint",
            "created_at": "UTC timestamp",
            "last_seen_at": "UTC timestamp",
            "expires_at": "UTC timestamp (TTL)",
        },
    ),
    CollectionName.VERIFICATION_TOKENS: CollectionSpec(
        name=CollectionName.VERIFICATION_TOKENS,
        purpose="Email verification and password reset tokens (hashed, expiring).",
        fields={
            "token_hash": "unique SHA-256 of the emailed token",
            "user_id": "ObjectId -> users._id",
            "purpose": "email_verification | password_reset",
            "created_at": "UTC timestamp",
            "expires_at": "UTC timestamp (TTL)",
            "used_at": "UTC timestamp or null",
        },
    ),
    CollectionName.RATE_LIMITS: CollectionSpec(
        name=CollectionName.RATE_LIMITS,
        purpose="Fixed-window counters for abuse protection. Mongo-backed so limits survive restarts and work across instances.",
        fields={
            "key": "unique bucket key including the window start",
            "window_start": "UTC start of the fixed window",
            "count": "requests in this window",
            "expires_at": "UTC timestamp (TTL)",
        },
    ),
    CollectionName.CONTRIBUTION_META: CollectionSpec(
        name=CollectionName.CONTRIBUTION_META,
        purpose="Separated abuse metadata for a guest entry. Never read by owner, public or export routes.",
        fields={
            "contribution_id": "ObjectId -> contributions._id",
            "ip_hmac": "HMAC-SHA256 of the client IP",
            "user_agent_hmac": "HMAC-SHA256 of the user agent",
            "content_hash": "SHA-256 of the normalized text, for duplicate detection",
            "created_at": "UTC timestamp (TTL)",
            "expires_at": "UTC timestamp (TTL)",
        },
    ),
}
