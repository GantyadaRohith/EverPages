"""Diary repository."""

from __future__ import annotations

from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.asynchronous.collection import AsyncCollection

from app.database.collections import CollectionName
from app.models.documents import Diary
from app.repositories.base import BaseRepository
from app.utils.datetime import safe_object_id, utc_now


class DiaryRepository(BaseRepository[Diary]):
    model = Diary
    collection_name = CollectionName.DIARIES.value

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        super().__init__(collection)

    async def find_by_slug(self, slug: str) -> Diary | None:
        return await self.find_one({"slug": slug})

    async def list_by_owner(
        self, owner_id: ObjectId, *, limit: int = 20, skip: int = 0
    ) -> list[Diary]:
        return await self.find_many(
            {"owner_id": owner_id},
            limit=limit,
            skip=skip,
            sort=[("created_at", -1)],
        )

    async def count_by_owner(self, owner_id: ObjectId) -> int:
        return await self.count({"owner_id": owner_id})

    async def adjust_contribution_count(
        self, diary_id: ObjectId, delta: int
    ) -> None:
        """Keep the denormalised counter in sync (never below zero)."""
        await self._collection.update_one(
            {"_id": diary_id, "contribution_count": {"$gte": 0}},
            {
                "$inc": {"contribution_count": delta},
                "$set": {"updated_at": utc_now()},
            },
        )

    async def recalculate_contribution_count(
        self, diary_id: ObjectId, contributions: AsyncCollection[dict[str, Any]]
    ) -> None:
        """Repair the counter from the source of truth."""
        total = await contributions.count_documents({"diary_id": diary_id})
        object_id = safe_object_id(diary_id)
        if object_id is None:
            return
        await self._collection.find_one_and_update(
            {"_id": object_id},
            {"$set": {"contribution_count": total, "updated_at": utc_now()}},
            return_document=ReturnDocument.AFTER,
        )
