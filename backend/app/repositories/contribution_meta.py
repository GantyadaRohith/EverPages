"""Separated abuse metadata for guest entries.

Only the public guest service and the future abuse-report service may use this
repository. Owner, public and export response models must never include it.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from bson import ObjectId
from pymongo.asynchronous.collection import AsyncCollection

from app.core.config import settings
from app.database.collections import CollectionName
from app.models.documents import ContributionMeta
from app.repositories.base import BaseRepository


class ContributionMetaRepository(BaseRepository[ContributionMeta]):
    model = ContributionMeta
    collection_name = CollectionName.CONTRIBUTION_META.value

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        super().__init__(collection)

    async def insert_meta(self, meta: ContributionMeta) -> ContributionMeta:
        document = meta.to_document()
        document["expires_at"] = meta.created_at + timedelta(
            days=settings.contribution_meta_retention_days
        )
        await self._collection.insert_one(document)
        return meta

    async def find_recent_duplicate(
        self, ip_hmac: str, content_hash: str, *, hours: int = 24
    ) -> ContributionMeta | None:
        since = datetime.now(timezone.utc) - timedelta(hours=hours)
        return await self.find_one(
            {
                "ip_hmac": ip_hmac,
                "content_hash": content_hash,
                "created_at": {"$gte": since},
            }
        )

    async def delete_for_contribution(self, contribution_id: ObjectId) -> None:
        await self._collection.delete_one({"contribution_id": contribution_id})
