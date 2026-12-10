"""Generic repository base class for async MongoDB collections."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.asynchronous.collection import AsyncCollection

from app.models.base import DocumentModel, utc_now
from app.utils.datetime import safe_object_id

ModelT = TypeVar("ModelT", bound=DocumentModel)


class BaseRepository(Generic[ModelT]):
    """Small CRUD surface shared by concrete repositories.

    Repositories are the only layer that talks to MongoDB directly.
    """

    model: type[ModelT]
    collection_name: str

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        self._collection = collection

    # -- reads ------------------------------------------------------------
    async def find_by_id(self, document_id: str | ObjectId) -> ModelT | None:
        object_id = safe_object_id(document_id)
        if object_id is None:
            return None
        document = await self._collection.find_one({"_id": object_id})
        return self.model.model_validate(document) if document else None

    async def find_one(self, filters: dict[str, Any]) -> ModelT | None:
        document = await self._collection.find_one(filters)
        return self.model.model_validate(document) if document else None

    async def find_many(
        self,
        filters: dict[str, Any] | None = None,
        *,
        limit: int = 20,
        skip: int = 0,
        sort: list[tuple[str, int]] | None = None,
    ) -> list[ModelT]:
        cursor = (
            self._collection.find(filters or {})
            .skip(max(skip, 0))
            .limit(max(1, min(limit, 100)))
        )
        if sort:
            cursor = cursor.sort(sort)
        return [self.model.model_validate(doc) async for doc in cursor]

    async def count(self, filters: dict[str, Any] | None = None) -> int:
        return await self._collection.count_documents(filters or {})

    async def exists(self, filters: dict[str, Any]) -> bool:
        return await self._collection.find_one(filters, projection={"_id": 1}) is not None

    # -- writes -----------------------------------------------------------
    async def insert(self, document: ModelT) -> ModelT:
        payload = document.to_document()
        # A service may pre-generate the id so it can bind encrypted content
        # to that id before the insert. The serializer may turn it into a
        # string, so store it as an ObjectId again.
        if document.id is None:
            payload.pop("_id", None)
        else:
            payload["_id"] = ObjectId(str(document.id))
        result = await self._collection.insert_one(payload)
        document.id = result.inserted_id
        return document

    async def update_by_id(
        self,
        document_id: str | ObjectId,
        changes: dict[str, Any],
        *,
        touch_updated_at: bool = True,
    ) -> ModelT | None:
        object_id = safe_object_id(document_id)
        if object_id is None:
            return None
        updates = dict(changes)
        if touch_updated_at and "updated_at" not in updates:
            updates["updated_at"] = utc_now()
        document = await self._collection.find_one_and_update(
            {"_id": object_id},
            {"$set": updates},
            return_document=ReturnDocument.AFTER,
        )
        return self.model.model_validate(document) if document else None

    async def delete_by_id(self, document_id: str | ObjectId) -> bool:
        object_id = safe_object_id(document_id)
        if object_id is None:
            return False
        result = await self._collection.delete_one({"_id": object_id})
        return result.deleted_count == 1

    async def delete_expired(self, field: str = "expires_at") -> int:
        result = await self._collection.delete_many(
            {field: {"$lt": utc_now()}}
        )
        return result.deleted_count

    # -- helpers ----------------------------------------------------------
    @staticmethod
    def touch() -> dict[str, datetime]:
        return {"updated_at": utc_now()}
