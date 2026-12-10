"""Future letter endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUserDep, LetterServiceDep
from app.core.encryption import ContentCipher
from app.models.documents import FutureLetter
from app.schemas.common import PaginationMeta
from app.schemas.letter import LetterCreate, LetterListResponse, LetterPublic
from app.services.content_crypto import letter_text
from app.services.diary_service import pagination_meta

router = APIRouter(prefix="/letters", tags=["Future letters"])


def to_public(letter: FutureLetter) -> LetterPublic:
    subject, body = letter_text(letter, ContentCipher.from_settings())
    return LetterPublic(
        id=str(letter.id),
        diary_id=str(letter.diary_id) if letter.diary_id else None,
        recipient_email=str(letter.recipient_email),
        subject=subject,
        body=body,
        deliver_at=letter.deliver_at,
        status=letter.status,
        created_at=letter.created_at,
    )


@router.post(
    "",
    response_model=LetterPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Schedule a letter for a future date",
    description=(
        "The letter is stored and listed. Email delivery is not connected yet, "
        "so the status stays 'scheduled'."
    ),
)
async def create_letter(
    payload: LetterCreate, user: CurrentUserDep, service: LetterServiceDep
) -> LetterPublic:
    letter = await service.create(user, payload)
    return to_public(letter)


@router.get(
    "",
    response_model=LetterListResponse,
    summary="List letters you wrote",
)
async def list_letters(
    user: CurrentUserDep,
    service: LetterServiceDep,
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=50),
) -> LetterListResponse:
    items, total, page, per_page = await service.list_owned(
        user, page=page, per_page=per_page
    )
    return LetterListResponse(
        data=[to_public(item) for item in items],
        meta=PaginationMeta(**pagination_meta(page, per_page, total)),
    )


@router.get(
    "/{letter_id}",
    response_model=LetterPublic,
    summary="Read one of your letters",
)
async def read_letter(
    letter_id: str, user: CurrentUserDep, service: LetterServiceDep
) -> LetterPublic:
    letter = await service.get_owned(letter_id, user)
    return to_public(letter)


@router.post(
    "/{letter_id}/cancel",
    response_model=LetterPublic,
    summary="Cancel a scheduled letter",
)
async def cancel_letter(
    letter_id: str, user: CurrentUserDep, service: LetterServiceDep
) -> LetterPublic:
    letter = await service.cancel(letter_id, user)
    return to_public(letter)


@router.delete(
    "/{letter_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a scheduled letter",
)
async def delete_letter(
    letter_id: str, user: CurrentUserDep, service: LetterServiceDep
) -> Response:
    await service.delete(letter_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
