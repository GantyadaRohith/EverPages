"""Session and verification-token repositories."""

from __future__ import annotations

from typing import Any

from bson import ObjectId
from pymongo.asynchronous.collection import AsyncCollection

from app.database.collections import CollectionName
from app.models.documents import Session, VerificationToken
from app.models.enums import TokenPurpose
from app.repositories.base import BaseRepository
from app.utils.datetime import safe_object_id


class SessionRepository(BaseRepository[Session]):
    model = Session
    collection_name = CollectionName.SESSIONS.value

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        super().__init__(collection)

    async def find_by_token_hash(self, token_hash: str) -> Session | None:
        return await self.find_one({"token_hash": token_hash})

    async def delete_for_user(self, user_id: str | ObjectId) -> int:
        """Revoke every session of a user (password reset, account lock)."""
        object_id = safe_object_id(user_id)
        if object_id is None:
            return 0
        result = await self._collection.delete_many({"user_id": object_id})
        return result.deleted_count


class VerificationTokenRepository(BaseRepository[VerificationToken]):
    model = VerificationToken
    collection_name = CollectionName.VERIFICATION_TOKENS.value

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        super().__init__(collection)

    async def find_by_token_hash(self, token_hash: str) -> VerificationToken | None:
        return await self.find_one({"token_hash": token_hash})

    async def find_for_user(
        self, user_id: Any, purpose: TokenPurpose
    ) -> VerificationToken | None:
        return await self.find_one({"user_id": user_id, "purpose": str(purpose)})

    async def delete_for_user(
        self, user_id: ObjectId, purpose: TokenPurpose
    ) -> int:
        result = await self._collection.delete_many(
            {"user_id": user_id, "purpose": str(purpose)}
        )
        return result.deleted_count
