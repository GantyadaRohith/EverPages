"""Time capsule rules: a sealed note that opens on a chosen date."""

from __future__ import annotations

from datetime import datetime, timezone

from bson import ObjectId

from app.core.encryption import ContentCipher
from app.core.exceptions import NotFoundError, ValidationError
from app.models.documents import Diary, TimeCapsule, User
from app.services.content_crypto import encrypt_capsule_content
from app.repositories.capsules import CapsuleRepository
from app.schemas.capsule import CapsuleCreate
from app.services.diary_service import DEFAULT_PER_PAGE, clamp_pagination


def ensure_future(moment: datetime, *, field: str = "date") -> datetime:
    """Require a timezone-aware datetime in the future; return it as UTC."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc)
    if moment <= datetime.now(timezone.utc):
        raise ValidationError(f"The {field} must be in the future.")
    return moment


class CapsuleService:
    def __init__(self, capsules: CapsuleRepository) -> None:
        self._capsules = capsules

    async def create(
        self, owner: User, diary: Diary, payload: CapsuleCreate
    ) -> TimeCapsule:
        if diary.owner_id != owner.id:
            raise NotFoundError("Diary not found.")
        document_id = ObjectId()
        cipher = ContentCipher.from_settings()
        capsule = TimeCapsule(
            id=document_id,
            owner_id=owner.id,
            diary_id=diary.id,
            title=payload.title,
            content=None,
            content_ciphertext=encrypt_capsule_content(
                cipher, document_id, payload.content
            ),
            unlock_at=ensure_future(payload.unlock_at, field="unlock date"),
        )
        return await self._capsules.insert(capsule)

    async def list_owned(
        self, owner: User, *, page: int = 1, per_page: int = DEFAULT_PER_PAGE
    ) -> tuple[list[TimeCapsule], int, int, int]:
        page, per_page = clamp_pagination(page, per_page)
        items = await self._capsules.list_by_owner(
            owner.id, limit=per_page, skip=(page - 1) * per_page
        )
        total = await self._capsules.count_by_owner(owner.id)
        return items, total, page, per_page

    async def get_owned(self, capsule_id: str, owner: User) -> TimeCapsule:
        capsule = await self._capsules.find_by_id(capsule_id)
        if capsule is None or capsule.owner_id != owner.id:
            raise NotFoundError("Capsule not found.")
        return capsule

    async def update(
        self, capsule_id: str, owner: User, changes: dict[str, object]
    ) -> TimeCapsule:
        """Update only while the capsule is still sealed."""
        capsule = await self.get_owned(capsule_id, owner)
        if is_open(capsule):
            raise ValidationError("An opened capsule cannot be changed.")
        if "unlock_at" in changes:
            changes["unlock_at"] = ensure_future(
                changes["unlock_at"], field="unlock date"  # type: ignore[arg-type]
            )
        updated = await self._capsules.update_by_id(capsule.id, changes)
        if updated is None:
            raise NotFoundError("Capsule not found.")
        return updated

    async def delete(self, capsule_id: str, owner: User) -> None:
        capsule = await self.get_owned(capsule_id, owner)
        if capsule.id is not None:
            await self._capsules.delete_by_id(capsule.id)


def is_open(capsule: TimeCapsule) -> bool:
    unlock_at = capsule.unlock_at
    if unlock_at.tzinfo is None:
        unlock_at = unlock_at.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) >= unlock_at
