"""Owner-side contribution rules.

Guests submit through the public service. Guests cannot edit or delete an
entry after it is sent; only the diary owner manages entries.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.models.documents import Contribution, Diary, User
from app.models.enums import ContributionStatus
from app.repositories.contributions import ContributionRepository
from app.repositories.diaries import DiaryRepository
from app.schemas.contribution import ContributionFlagsUpdate
from app.services.diary_service import DEFAULT_PER_PAGE, clamp_pagination


def is_sealed(contribution: Contribution, now: datetime | None = None) -> bool:
    if contribution.unlock_at is None:
        return False
    moment = now or datetime.now(timezone.utc)
    unlock_at = contribution.unlock_at
    if unlock_at.tzinfo is None:
        unlock_at = unlock_at.replace(tzinfo=timezone.utc)
    return unlock_at > moment


class ContributionService:
    def __init__(
        self, diaries: DiaryRepository, contributions: ContributionRepository
    ) -> None:
        self._diaries = diaries
        self._contributions = contributions

    async def list_for_diary(
        self,
        diary: Diary,
        owner: User,
        *,
        page: int = 1,
        per_page: int = DEFAULT_PER_PAGE,
        search: str | None = None,
        relationship: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        anonymous_only: bool = False,
        favourites_only: bool = False,
        unread_only: bool = False,
        archived: bool | None = None,
        pending_only: bool = False,
    ) -> tuple[list[Contribution], int, int, int]:
        if diary.owner_id != owner.id:
            # 404, not 403: do not reveal that another person's diary exists.
            raise NotFoundError("Diary not found.")
        if diary.id is None:
            raise NotFoundError("Diary not found.")
        page, per_page = clamp_pagination(page, per_page)
        filters: dict[str, Any] = {"diary_id": diary.id}
        if search and search.strip():
            filters["$or"] = [
                {"author_name": {"$regex": search.strip(), "$options": "i"}},
                {"title": {"$regex": search.strip(), "$options": "i"}},
            ]
        if relationship:
            filters["relationship"] = relationship
        if date_from or date_to:
            created: dict[str, datetime] = {}
            if date_from:
                created["$gte"] = date_from
            if date_to:
                created["$lte"] = date_to
            filters["created_at"] = created
        if anonymous_only:
            filters["displayed_anonymously"] = True
        if favourites_only:
            filters["is_favourite"] = True
        if unread_only:
            filters["is_read"] = False
        if archived is not None:
            filters["is_archived"] = archived
        if pending_only:
            filters["is_approved"] = False

        items = await self._contributions.find_many(
            filters,
            limit=per_page,
            skip=(page - 1) * per_page,
            sort=[("created_at", -1)],
        )
        total = await self._contributions.count(filters)
        return items, total, page, per_page

    async def get_owned(
        self, diary: Diary, contribution_id: str, owner: User
    ) -> Contribution:
        if diary.owner_id != owner.id:
            raise NotFoundError("Diary not found.")
        contribution = await self._contributions.find_by_id(contribution_id)
        if contribution is None or contribution.diary_id != diary.id:
            raise NotFoundError("Entry not found.")
        return contribution

    async def update_flags(
        self,
        diary: Diary,
        contribution_id: str,
        owner: User,
        payload: ContributionFlagsUpdate,
    ) -> Contribution:
        contribution = await self.get_owned(diary, contribution_id, owner)
        changes = payload.model_dump(exclude_unset=True, exclude_none=True)
        if not changes:
            return contribution
        if "is_approved" in changes:
            # Rejecting an entry hides it; approving a pending one publishes it.
            changes["status"] = (
                ContributionStatus.PUBLISHED
                if changes["is_approved"]
                else ContributionStatus.HIDDEN
            )
        updated = await self._contributions.update_by_id(contribution.id, changes)
        if updated is None:
            raise NotFoundError("Entry not found.")
        return updated

    async def set_status(
        self,
        diary: Diary,
        contribution_id: str,
        owner: User,
        status: ContributionStatus,
    ) -> Contribution:
        if diary.owner_id != owner.id:
            raise NotFoundError("Diary not found.")
        contribution = await self.get_owned(diary, contribution_id, owner)
        changes: dict[str, Any] = {"status": status}
        if status == ContributionStatus.PUBLISHED:
            changes["is_approved"] = True
        elif status == ContributionStatus.HIDDEN:
            changes["is_approved"] = False
        updated = await self._contributions.update_by_id(contribution.id, changes)
        if updated is None:
            raise NotFoundError("Entry not found.")
        return updated

    async def delete(self, diary: Diary, contribution_id: str, owner: User) -> None:
        contribution = await self.get_owned(diary, contribution_id, owner)
        if contribution.id is None:
            raise NotFoundError("Entry not found.")
        await self._contributions.delete_by_id(contribution.id)
        if diary.id is not None:
            await self._diaries.adjust_contribution_count(diary.id, -1)

    async def mark_read(self, diary: Diary, contribution_id: str, owner: User) -> Contribution:
        return await self.update_flags(
            diary, contribution_id, owner, ContributionFlagsUpdate(is_read=True)
        )


def ensure_not_sealed(contribution: Contribution) -> None:
    if is_sealed(contribution):
        raise ValidationError("This entry is sealed until its unlock date.")
