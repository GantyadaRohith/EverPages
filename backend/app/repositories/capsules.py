"""Time capsule repository."""

from __future__ import annotations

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
