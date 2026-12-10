"""Notification repository."""

from __future__ import annotations

from typing import Any

from bson import ObjectId
from pymongo.asynchronous.collection import AsyncCollection

from app.database.collections import CollectionName
from app.models.base import utc_now
from app.models.documents import Notification
from app.repositories.base import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    model = Notification
    collection_name = CollectionName.NOTIFICATIONS.value

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        super().__init__(collection)

    async def list_for_user(
        self, user_id: ObjectId, *, limit: int = 20, skip: int = 0
    ) -> list[Notification]:
        return await self.find_many(
            {"user_id": user_id},
            limit=limit,
            skip=skip,
            sort=[("created_at", -1)],
        )

    async def count_unread(self, user_id: ObjectId) -> int:
        return await self.count({"user_id": user_id, "read_at": None})

    async def mark_all_read(self, user_id: ObjectId) -> int:
        result = await self._collection.update_many(
            {"user_id": user_id, "read_at": None},
            {"$set": {"read_at": utc_now(), "updated_at": utc_now()}},
        )
        return result.modified_count
