"""Contribution business rules."""

from __future__ import annotations

from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.models.documents import Contribution, Diary, User
from app.models.enums import ContributionStatus
from app.repositories.contributions import ContributionRepository
from app.repositories.diaries import DiaryRepository
from app.schemas.contribution import ContributionCreate, ContributionUpdate
from app.services.diary_service import DEFAULT_PER_PAGE, clamp_pagination

PUBLIC_STATUSES = [ContributionStatus.PUBLISHED.value]


class ContributionService:
    def __init__(
        self, diaries: DiaryRepository, contributions: ContributionRepository
    ) -> None:
        self._diaries = diaries
        self._contributions = contributions

    async def create(
        self, diary: Diary, author: User, payload: ContributionCreate
    ) -> Contribution:
        if diary.id is None:
            raise NotFoundError("Diary not found.")
        if author.id is None or author.id == diary.owner_id:
            raise PermissionDeniedError(
                "You cannot write an entry in your own diary."
            )

        existing = await self._contributions.find_for_author(diary.id, author.id)
        if existing is not None:
            raise ConflictError("You already wrote an entry in this diary.")

        contribution = Contribution(
            diary_id=diary.id,
            author_id=author.id,
            author_name=(payload.author_name or author.display_name).strip(),
            entry_type=payload.entry_type,
            title=payload.title,
            content=payload.content,
            status=ContributionStatus.PUBLISHED,
        )
        stored = await self._contributions.insert(contribution)
        await self._diaries.adjust_contribution_count(diary.id, 1)
        return stored

    async def list_for_diary(
        self,
        diary: Diary,
        reader: User,
        *,
        page: int = 1,
        per_page: int = DEFAULT_PER_PAGE,
    ) -> tuple[list[Contribution], int, int, int]:
        if diary.id is None:
            raise NotFoundError("Diary not found.")
        page, per_page = clamp_pagination(page, per_page)
        statuses = None if diary.owner_id == reader.id else PUBLIC_STATUSES
        items = await self._contributions.list_for_diary(
            diary.id,
            limit=per_page,
            skip=(page - 1) * per_page,
            statuses=statuses,
        )
        total = await self._contributions.count_for_diary(diary.id, statuses)
        return items, total, page, per_page

    async def get(self, diary: Diary, contribution_id: str) -> Contribution:
        contribution = await self._contributions.find_by_id(contribution_id)
        if contribution is None or contribution.diary_id != diary.id:
            raise NotFoundError("Entry not found.")
        return contribution

    async def update(
        self, diary: Diary, contribution_id: str, author: User, payload: ContributionUpdate
    ) -> Contribution:
        contribution = await self.get(diary, contribution_id)
        if contribution.author_id != author.id:
            raise PermissionDeniedError("Only the author can edit this entry.")

        changes = payload.model_dump(exclude_unset=True, exclude_none=True)
        if not changes or contribution.id is None:
            return contribution
        updated = await self._contributions.update_by_id(contribution.id, changes)
        if updated is None:
            raise NotFoundError("Entry not found.")
        return updated

    async def delete(self, diary: Diary, contribution_id: str, user: User) -> None:
        contribution = await self.get(diary, contribution_id)
        is_author = contribution.author_id == user.id
        is_owner = diary.owner_id == user.id
        if not (is_author or is_owner):
            raise PermissionDeniedError("You cannot remove this entry.")
        if contribution.id is None:
            raise NotFoundError("Entry not found.")
        await self._contributions.delete_by_id(contribution.id)
        if diary.id is not None:
            await self._diaries.adjust_contribution_count(diary.id, -1)

    async def set_status(
        self,
        diary: Diary,
        contribution_id: str,
        owner: User,
        status: ContributionStatus,
    ) -> Contribution:
        """Moderation by the diary owner: hide or restore an entry."""
        if diary.owner_id != owner.id:
            raise PermissionDeniedError("Only the diary owner can change this entry.")
        contribution = await self.get(diary, contribution_id)
        if contribution.id is None:
            raise NotFoundError("Entry not found.")
        updated = await self._contributions.update_by_id(
            contribution.id, {"status": status}
        )
        if updated is None:
            raise NotFoundError("Entry not found.")
        return updated
