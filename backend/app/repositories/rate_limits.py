"""Mongo-backed fixed-window counters."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo import ReturnDocument
from pymongo.asynchronous.collection import AsyncCollection

from app.database.collections import CollectionName
from app.models.documents import RateLimitRecord
from app.repositories.base import BaseRepository


class RateLimitRepository(BaseRepository[RateLimitRecord]):
    model = RateLimitRecord
    collection_name = CollectionName.RATE_LIMITS.value

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        super().__init__(collection)

    async def increment(self, key: str, window_seconds: int) -> int:
        """Add one to the bucket and return the new count.

        The key already contains the window start, so concurrent instances
        never share a stale count.
        """
        now = datetime.now(timezone.utc)
        expires = now + timedelta(seconds=window_seconds + 60)
        document = await self._collection.find_one_and_update(
            {"key": key},
            {
                "$inc": {"count": 1},
                "$setOnInsert": {
                    "created_at": now,
                    "updated_at": now,
                    "window_start": now,
                    "expires_at": expires,
                },
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return int(document.get("count", 1)) if document else 1

    async def delete_key(self, key: str) -> None:
        await self._collection.delete_one({"key": key})
