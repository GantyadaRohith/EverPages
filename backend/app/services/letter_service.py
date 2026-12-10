"""Future letter rules. Delivery needs an email provider and is not wired yet."""

from __future__ import annotations

from bson import ObjectId

from app.core.config import settings
from app.core.encryption import ContentCipher
from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.models.documents import FutureLetter, User
from app.models.enums import LetterStatus
from app.repositories.diaries import DiaryRepository
from app.repositories.letters import LetterRepository
from app.schemas.letter import LetterCreate
from app.services.capsule_service import ensure_future
from app.services.content_crypto import encrypt_letter_text
from app.services.diary_service import DEFAULT_PER_PAGE, clamp_pagination


class LetterService:
    def __init__(self, letters: LetterRepository, diaries: DiaryRepository) -> None:
        self._letters = letters
        self._diaries = diaries

    async def create(
        self, author: User, payload: LetterCreate
    ) -> FutureLetter:
        # Deliverable mail needs a verified sender address. Development and
        # tests keep working without an SMTP provider.
        if settings.is_production and not author.is_verified:
            raise PermissionDeniedError(
                "Verify your email address before you schedule a letter."
            )
        diary_id = None
        if payload.diary_id:
            diary = await self._diaries.find_by_id(payload.diary_id)
            if diary is None or diary.owner_id != author.id:
                raise NotFoundError("Diary not found.")
            diary_id = diary.id

        document_id = ObjectId()
        cipher = ContentCipher.from_settings()
        subject_ciphertext, body_ciphertext = encrypt_letter_text(
            cipher, document_id, payload.subject, payload.body
        )
        letter = FutureLetter(
            id=document_id,
            author_id=author.id,
            diary_id=diary_id,
            recipient_email=str(payload.recipient_email).strip().lower(),
            subject=None,
            body=None,
            subject_ciphertext=subject_ciphertext,
            body_ciphertext=body_ciphertext,
            deliver_at=ensure_future(payload.deliver_at, field="delivery date"),
            status=LetterStatus.SCHEDULED,
        )
        return await self._letters.insert(letter)

    async def list_owned(
        self, author: User, *, page: int = 1, per_page: int = DEFAULT_PER_PAGE
    ) -> tuple[list[FutureLetter], int, int, int]:
        page, per_page = clamp_pagination(page, per_page)
        items = await self._letters.list_by_author(
            author.id, limit=per_page, skip=(page - 1) * per_page
        )
        total = await self._letters.count_by_author(author.id)
        return items, total, page, per_page

    async def get_owned(self, letter_id: str, author: User) -> FutureLetter:
        letter = await self._letters.find_by_id(letter_id)
        if letter is None or letter.author_id != author.id:
            raise NotFoundError("Letter not found.")
        return letter

    async def cancel(self, letter_id: str, author: User) -> FutureLetter:
        letter = await self.get_owned(letter_id, author)
        if str(letter.status) == LetterStatus.DELIVERED:
            raise ValidationError("A delivered letter cannot be cancelled.")
        updated = await self._letters.update_by_id(
            letter.id, {"status": LetterStatus.CANCELLED}
        )
        if updated is None:
            raise NotFoundError("Letter not found.")
        return updated

    async def delete(self, letter_id: str, author: User) -> None:
        letter = await self.get_owned(letter_id, author)
        if str(letter.status) == LetterStatus.DELIVERED:
            raise ValidationError("A delivered letter cannot be deleted.")
        if letter.id is not None:
            await self._letters.delete_by_id(letter.id)
