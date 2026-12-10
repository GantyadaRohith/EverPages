"""Contribution repository."""

from __future__ import annotations

from typing import Any

from bson import ObjectId
from pymongo.asynchronous.collection import AsyncCollection

from app.database.collections import CollectionName
from app.models.documents import Contribution
from app.repositories.base import BaseRepository
from app.utils.datetime import safe_object_id


class ContributionRepository(BaseRepository[Contribution]):
    model = Contribution
    collection_name = CollectionName.CONTRIBUTIONS.value

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        super().__init__(collection)

    async def list_for_diary(
        self,
        diary_id: ObjectId,
        *,
        limit: int = 20,
        skip: int = 0,
        statuses: list[str] | None = None,
    ) -> list[Contribution]:
        filters: dict[str, Any] = {"diary_id": diary_id}
        if statuses:
            filters["status"] = {"$in": statuses}
        return await self.find_many(
            filters, limit=limit, skip=skip, sort=[("created_at", -1)]
        )

    async def count_for_diary(
        self, diary_id: ObjectId, statuses: list[str] | None = None
    ) -> int:
        filters: dict[str, Any] = {"diary_id": diary_id}
        if statuses:
            filters["status"] = {"$in": statuses}
        return await self.count(filters)

    async def find_for_author(
        self, diary_id: ObjectId, author_id: ObjectId | None
    ) -> Contribution | None:
        if author_id is None:
            return None
        return await self.find_one({"diary_id": diary_id, "author_id": author_id})

    async def delete_for_diary(self, diary_id: ObjectId) -> int:
        result = await self._collection.delete_many({"diary_id": diary_id})
        return result.deleted_count

    async def count_for_diary_id(self, diary_id: str) -> int:
        object_id = safe_object_id(diary_id)
        if object_id is None:
            return 0
        return await self.count({"diary_id": object_id})
