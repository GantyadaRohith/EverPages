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
        extra: dict[str, Any] | None = None,
    ) -> list[Contribution]:
        filters: dict[str, Any] = {"diary_id": diary_id}
        if statuses:
            filters["status"] = {"$in": statuses}
        if extra:
            filters.update(extra)
        return await self.find_many(
            filters, limit=limit, skip=skip, sort=[("created_at", -1)]
        )

    async def count_for_diary(
        self,
        diary_id: ObjectId,
        statuses: list[str] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> int:
        filters: dict[str, Any] = {"diary_id": diary_id}
        if statuses:
            filters["status"] = {"$in": statuses}
        if extra:
            filters.update(extra)
        return await self.count(filters)

    async def delete_for_diary(self, diary_id: ObjectId) -> int:
        result = await self._collection.delete_many({"diary_id": diary_id})
        return result.deleted_count

    async def list_public(
        self,
        diary_id: ObjectId,
        *,
        limit: int = 20,
        skip: int = 0,
        now: object | None = None,
    ) -> list[Contribution]:
        """Approved, published, archived-free and unsealed entries only."""
        from datetime import datetime, timezone
        from app.models.enums import ContributionStatus

        moment = now if isinstance(now, datetime) else datetime.now(timezone.utc)
        extra = {
            "is_approved": True,
            "is_archived": False,
            "status": ContributionStatus.PUBLISHED.value,
            "$or": [{"unlock_at": None}, {"unlock_at": {"$lte": moment}}],
        }
        return await self.list_for_diary(diary_id, limit=limit, skip=skip, extra=extra)

    async def count_public(self, diary_id: ObjectId) -> int:
        from datetime import datetime, timezone
        from app.models.enums import ContributionStatus

        moment = datetime.now(timezone.utc)
        return await self.count_for_diary(
            diary_id,
            extra={
                "is_approved": True,
                "is_archived": False,
                "status": ContributionStatus.PUBLISHED.value,
                "$or": [{"unlock_at": None}, {"unlock_at": {"$lte": moment}}],
            },
        )

    async def count_for_diary_id(self, diary_id: str) -> int:
        object_id = safe_object_id(diary_id)
        if object_id is None:
            return 0
        return await self.count({"diary_id": object_id})
