"""Time capsule repository."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from bson import ObjectId
from pymongo.asynchronous.collection import AsyncCollection

from app.database.collections import CollectionName
from app.models.documents import TimeCapsule
from app.repositories.base import BaseRepository


class CapsuleRepository(BaseRepository[TimeCapsule]):
    model = TimeCapsule
    collection_name = CollectionName.TIME_CAPSULES.value

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        super().__init__(collection)

    async def list_by_owner(
        self, owner_id: ObjectId, *, limit: int = 20, skip: int = 0
    ) -> list[TimeCapsule]:
        return await self.find_many(
            {"owner_id": owner_id},
            limit=limit,
            skip=skip,
            sort=[("unlock_at", 1)],
        )

    async def count_by_owner(self, owner_id: ObjectId) -> int:
        return await self.count({"owner_id": owner_id})

    async def find_due(
        self, now: datetime, *, limit: int = 50
    ) -> list[TimeCapsule]:
        """Sealed capsules whose unlock date has passed."""
        return await self.find_many(
            {"is_unlocked": False, "unlock_at": {"$lte": now}},
            limit=limit,
            sort=[("unlock_at", 1)],
        )

    async def mark_unlocked(self, capsule_id: ObjectId, now: datetime) -> bool:
        """Atomically flip the lock once. Returns True on the first flip."""
        result = await self._collection.update_one(
            {"_id": capsule_id, "is_unlocked": False},
            {"$set": {"is_unlocked": True, "updated_at": now}},
        )
        return result.modified_count == 1
