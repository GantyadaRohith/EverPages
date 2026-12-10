"""Future letter repository."""

from __future__ import annotations

from typing import Any

from bson import ObjectId
from pymongo.asynchronous.collection import AsyncCollection

from app.database.collections import CollectionName
from app.models.documents import FutureLetter
from app.repositories.base import BaseRepository


class LetterRepository(BaseRepository[FutureLetter]):
    model = FutureLetter
    collection_name = CollectionName.FUTURE_LETTERS.value

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        super().__init__(collection)

    async def list_by_author(
        self, author_id: ObjectId, *, limit: int = 20, skip: int = 0
    ) -> list[FutureLetter]:
        return await self.find_many(
            {"author_id": author_id},
            limit=limit,
            skip=skip,
            sort=[("deliver_at", 1)],
        )

    async def count_by_author(self, author_id: ObjectId) -> int:
        return await self.count({"author_id": author_id})
