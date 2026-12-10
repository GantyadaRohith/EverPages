"""Index definitions and initialisation for every EverPages collection.

Rules:
* Timestamps are always UTC datetimes.
* Contributions and media are referenced by ObjectId, never embedded
  without a hard bound.
* TTL indexes remove expired sessions and tokens automatically.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from pymongo import ASCENDING as ASC
from pymongo import DESCENDING as DESC
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import settings
from app.database.collections import CollectionName

logger = logging.getLogger(__name__)

_SECONDS_PER_DAY = 86_400


@dataclass(frozen=True, slots=True)
class IndexSpec:
    """A declarative index definition."""

    keys: list[tuple[str, int]]
    name: str
    unique: bool = False
    expire_after_seconds: int | None = None
    partial_filter: dict[str, Any] | None = None
    sparse: bool = False
    description: str = ""

    def to_kwargs(self) -> dict[str, Any]:
        kwargs: dict[str, Any] = {"name": self.name}
        if self.unique:
            kwargs["unique"] = True
        if self.expire_after_seconds is not None:
            kwargs["expireAfterSeconds"] = self.expire_after_seconds
        if self.partial_filter is not None:
            kwargs["partialFilterExpression"] = self.partial_filter
        if self.sparse:
            kwargs["sparse"] = True
        return kwargs


@dataclass(frozen=True, slots=True)
class CollectionIndexes:
    collection: CollectionName
    indexes: list[IndexSpec] = field(default_factory=list)


INDEX_DEFINITIONS: list[CollectionIndexes] = [
    CollectionIndexes(
        collection=CollectionName.USERS,
        indexes=[
            IndexSpec([("email", ASC)], "uniq_users_email", unique=True,
                      description="One account per email."),
            IndexSpec([("username", ASC)], "uniq_users_username", unique=True,
                      description="Case-normalised unique handle."),
            IndexSpec([("created_at", DESC)], "users_created_at_desc"),
            IndexSpec([("is_active", ASC), ("created_at", DESC)], "users_active_created"),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.DIARIES,
        indexes=[
            IndexSpec([("slug", ASC)], "uniq_diaries_slug", unique=True),
            IndexSpec([("owner_id", ASC), ("created_at", DESC)], "diaries_owner_created",
                      description="Owner dashboard listing."),
            IndexSpec([("owner_id", ASC), ("status", ASC)], "diaries_owner_status"),
            IndexSpec([("privacy", ASC), ("updated_at", DESC)], "diaries_privacy_updated",
                      description="Public discover feed."),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.CONTRIBUTIONS,
        indexes=[
            IndexSpec([("diary_id", ASC), ("created_at", DESC)], "contributions_diary_created",
                      description="Diary timeline pagination."),
            IndexSpec([("author_id", ASC), ("created_at", DESC)], "contributions_author_created"),
            IndexSpec([("diary_id", ASC), ("status", ASC), ("created_at", DESC)],
                      "contributions_diary_status_created"),
            IndexSpec([("diary_id", ASC), ("is_approved", ASC), ("created_at", DESC)],
                      "contributions_diary_approved_created",
                      description="Owner moderation and public approved listing."),
            IndexSpec([("diary_id", ASC), ("is_favourite", ASC), ("created_at", DESC)],
                      "contributions_diary_favourite_created"),
            IndexSpec([("diary_id", ASC), ("is_archived", ASC), ("created_at", DESC)],
                      "contributions_diary_archived_created"),
            IndexSpec([("diary_id", ASC), ("is_read", ASC), ("created_at", DESC)],
                      "contributions_diary_read_created"),
            IndexSpec([("diary_id", ASC), ("unlock_at", ASC)], "contributions_diary_unlock",
                      description="Sealed entries become public after this date."),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.MEDIA,
        indexes=[
            IndexSpec([("storage_key", ASC)], "uniq_media_storage_key", unique=True),
            IndexSpec([("owner_id", ASC), ("created_at", DESC)], "media_owner_created"),
            IndexSpec([("diary_id", ASC)], "media_diary",
                      partial_filter={"diary_id": {"$type": "objectId"}},
                      description="Only media attached to a diary is indexed."),
            IndexSpec([("contribution_id", ASC)], "media_contribution",
                      partial_filter={"contribution_id": {"$type": "objectId"}}),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.TIME_CAPSULES,
        indexes=[
            IndexSpec([("owner_id", ASC), ("unlock_at", ASC)], "capsules_owner_unlock"),
            IndexSpec([("diary_id", ASC)], "capsules_diary"),
            IndexSpec([("unlock_at", ASC), ("is_unlocked", ASC)], "capsules_due",
                      description="Scheduler scan for capsules to unlock."),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.FUTURE_LETTERS,
        indexes=[
            IndexSpec([("author_id", ASC), ("deliver_at", ASC)], "letters_author_deliver"),
            IndexSpec([("deliver_at", ASC), ("status", ASC)], "letters_due",
                      description="Scheduler scan for letters to deliver."),
            IndexSpec([("diary_id", ASC)], "letters_diary", sparse=True),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.NOTIFICATIONS,
        indexes=[
            IndexSpec([("user_id", ASC), ("created_at", DESC)], "notifications_user_created"),
            IndexSpec([("user_id", ASC), ("read_at", ASC), ("created_at", DESC)],
                      "notifications_user_unread"),
            IndexSpec([("created_at", ASC)], "notifications_ttl_90d",
                      expire_after_seconds=90 * _SECONDS_PER_DAY,
                      description="Notifications expire after 90 days."),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.REPORTS,
        indexes=[
            IndexSpec([("status", ASC), ("created_at", DESC)], "reports_status_created",
                      description="Moderation queue."),
            IndexSpec([("target_type", ASC), ("target_id", ASC)], "reports_target"),
            IndexSpec([("reporter_id", ASC), ("created_at", DESC)], "reports_reporter_created"),
            IndexSpec([("reporter_id", ASC), ("target_type", ASC), ("target_id", ASC)],
                      "uniq_reports_reporter_target", unique=True,
                      description="One open-style report per user per target."),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.SESSIONS,
        indexes=[
            IndexSpec([("token_hash", ASC)], "uniq_sessions_token_hash", unique=True),
            IndexSpec([("user_id", ASC), ("last_seen_at", DESC)], "sessions_user_seen"),
            IndexSpec([("expires_at", ASC)], "sessions_ttl",
                      expire_after_seconds=0,
                      description="MongoDB removes sessions at expiry."),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.VERIFICATION_TOKENS,
        indexes=[
            IndexSpec([("token_hash", ASC)], "uniq_tokens_token_hash", unique=True),
            IndexSpec([("user_id", ASC), ("purpose", ASC)], "tokens_user_purpose"),
            IndexSpec([("expires_at", ASC)], "tokens_ttl",
                      expire_after_seconds=0,
                      description="Expired verification/reset tokens are removed."),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.RATE_LIMITS,
        indexes=[
            IndexSpec([("key", ASC)], "uniq_rate_limits_key", unique=True),
            IndexSpec([("expires_at", ASC)], "rate_limits_ttl",
                      expire_after_seconds=0,
                      description="Fixed-window counters disappear after their window."),
        ],
    ),
    CollectionIndexes(
        collection=CollectionName.CONTRIBUTION_META,
        indexes=[
            IndexSpec([("contribution_id", ASC)], "uniq_contribution_meta_entry", unique=True),
            IndexSpec([("ip_hmac", ASC), ("content_hash", ASC), ("created_at", DESC)],
                      "contribution_meta_duplicate_scan"),
            IndexSpec([("created_at", ASC)], "contribution_meta_ttl",
                      expire_after_seconds=settings.contribution_meta_retention_days
                      * _SECONDS_PER_DAY,
                      description="Abuse metadata is kept for a limited time, then removed."),
        ],
    ),
]


async def create_collection_if_missing(db: AsyncDatabase[Any], name: str) -> None:
    """Create an empty collection so it is visible before the first write."""
    existing = await db.list_collection_names()
    if name not in existing:
        try:
            await db.create_collection(name)
        except Exception:  # collection created concurrently
            logger.debug("collection already created", extra={"collection": name})


async def init_indexes(
    db: AsyncDatabase[Any], *, create_collections: bool = True
) -> dict[str, list[str]]:
    """Create collections and all indexes. Returns a per-collection report."""
    report: dict[str, list[str]] = {}
    for definition in INDEX_DEFINITIONS:
        name = definition.collection.value
        if create_collections:
            await create_collection_if_missing(db, name)
        created: list[str] = []
        for spec in definition.indexes:
            await db[name].create_index(spec.keys, **spec.to_kwargs())
            created.append(spec.name)
        report[name] = created
        logger.info(
            "indexes ready", extra={"collection": name, "indexes": len(created)}
        )
    return report


async def init_all_collections(db: AsyncDatabase[Any]) -> dict[str, list[str]]:
    """Alias kept for readability at call sites."""
    return await init_indexes(db)
