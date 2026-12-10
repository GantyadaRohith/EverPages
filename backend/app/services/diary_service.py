"""Diary business rules and ownership checks."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.security import hash_password
from app.models.documents import Diary, User
from app.models.enums import DiaryStatus, Privacy
from app.repositories.contributions import ContributionRepository
from app.repositories.diaries import DiaryRepository
from app.schemas.diary import DiaryCreate, DiaryUpdate
from app.utils.slug import slug_with_suffix, slugify

DEFAULT_PER_PAGE = 10
MAX_PER_PAGE = 50


def clamp_pagination(page: int, per_page: int) -> tuple[int, int]:
    """Return a safe ``(page, per_page)`` pair."""
    safe_page = max(1, page)
    safe_per_page = min(max(1, per_page), MAX_PER_PAGE)
    return safe_page, safe_per_page


class DiaryService:
    def __init__(
        self, diaries: DiaryRepository, contributions: ContributionRepository
    ) -> None:
        self._diaries = diaries
        self._contributions = contributions

    async def _unique_slug(self, title: str) -> str:
        base = slugify(title)
        candidate = base
        for _ in range(5):
            if not await self._diaries.find_by_slug(candidate):
                return candidate
            candidate = slug_with_suffix(base)
        raise RuntimeError("Could not generate a unique diary slug.")

    async def create(self, owner: User, payload: DiaryCreate) -> Diary:
        diary = Diary(
            owner_id=owner.id,
            title=payload.title,
            slug=await self._unique_slug(payload.title),
            description=payload.description,
            cover_theme=payload.cover_theme,
            privacy=payload.privacy,
            status=DiaryStatus.ACTIVE,
            allow_anonymous=payload.allow_anonymous,
            show_entries_publicly=payload.show_entries_publicly,
            moderation_enabled=payload.moderation_enabled,
        )
        return await self._diaries.insert(diary)

    async def list_owned(
        self, owner: User, *, page: int = 1, per_page: int = DEFAULT_PER_PAGE
    ) -> tuple[list[Diary], int, int, int]:
        page, per_page = clamp_pagination(page, per_page)
        items = await self._diaries.list_by_owner(
            owner.id, limit=per_page, skip=(page - 1) * per_page
        )
        total = await self._diaries.count_by_owner(owner.id)
        return items, total, page, per_page

    async def get_owned(self, diary_id: str, user: User) -> Diary:
        """Return the diary only when the caller owns it."""
        diary = await self._diaries.find_by_id(diary_id)
        if diary is None or diary.owner_id != user.id:
            # 404 instead of 403: do not reveal that the diary exists.
            raise NotFoundError("Diary not found.")
        return diary

    async def get_by_slug_for_reader(self, slug: str, reader: User) -> Diary:
        """Return a shared diary (unlisted/public) or one the reader owns."""
        diary = await self._diaries.find_by_slug(slug)
        if diary is None:
            raise NotFoundError("Diary not found.")
        if diary.owner_id == reader.id:
            return diary
        if diary.privacy == Privacy.PRIVATE or diary.status != DiaryStatus.ACTIVE:
            raise NotFoundError("Diary not found.")
        return diary

    async def get_for_reader(self, diary_id: str, reader: User) -> Diary:
        """Load a diary the reader may write in."""
        diary = await self._diaries.find_by_id(diary_id)
        if diary is None:
            raise NotFoundError("Diary not found.")
        if diary.owner_id == reader.id:
            return diary
        if diary.privacy == Privacy.PRIVATE or diary.status != DiaryStatus.ACTIVE:
            raise NotFoundError("Diary not found.")
        return diary

    async def update(self, diary_id: str, user: User, payload: DiaryUpdate) -> Diary:
        diary = await self.get_owned(diary_id, user)
        if diary.id is None:
            raise NotFoundError("Diary not found.")

        changes = payload.model_dump(exclude_unset=True, exclude_none=True)
        # The password is write-only; only its Argon2id hash is stored.
        if "password" in changes:
            password = changes.pop("password")
            if password:
                changes["password_hash"] = hash_password(password)
                changes["requires_password"] = True
            else:
                changes["password_hash"] = None
                changes["requires_password"] = False
        if not changes:
            return diary
        updated = await self._diaries.update_by_id(diary.id, changes)
        if updated is None:
            raise NotFoundError("Diary not found.")
        return updated

    async def delete(self, diary_id: str, user: User) -> None:
        diary = await self.get_owned(diary_id, user)
        if diary.id is None:
            raise NotFoundError("Diary not found.")
        # Contributions are referenced, so they must be removed explicitly.
        await self._contributions.delete_for_diary(diary.id)
        await self._diaries.delete_by_id(diary.id)


def ensure_owner(diary: Diary, user: User, message: str = "Only the diary owner can do this.") -> None:
    if diary.owner_id != user.id:
        raise PermissionDeniedError(message)


def pagination_meta(page: int, per_page: int, total: int) -> dict[str, Any]:
    return {
        "page": page,
        "per_page": per_page,
        "total": total,
        "has_more": page * per_page < total,
    }
