"""User repository."""

from __future__ import annotations

from typing import Any

from pymongo.asynchronous.collection import AsyncCollection

from app.database.collections import CollectionName
from app.models.documents import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User
    collection_name = CollectionName.USERS.value

    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        super().__init__(collection)

    async def find_by_email(self, email: str) -> User | None:
        return await self.find_one({"email": email.strip().lower()})

    async def find_by_username(self, username: str) -> User | None:
        return await self.find_one({"username": username.strip().lower()})
