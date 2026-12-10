"""Diary and owner-side contribution endpoints."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Query, Response, status

from app.api.deps import (
    ContributionServiceDep,
    CurrentUserDep,
    DiaryServiceDep,
)
from app.models.documents import Contribution, Diary
from app.schemas.common import PaginationMeta
from app.schemas.contribution import (
    ContributionFlagsUpdate,
    ContributionListResponse,
    ContributionPublic,
    ContributionStatusUpdate,
)
from app.schemas.diary import DiaryCreate, DiaryListResponse, DiaryPublic, DiaryUpdate
from app.services.contribution_service import is_sealed
from app.services.diary_service import pagination_meta

router = APIRouter(prefix="/diaries", tags=["Diaries"])


def to_public_diary(diary: Diary) -> DiaryPublic:
    return DiaryPublic(
        id=str(diary.id),
        owner_id=str(diary.owner_id),
        title=diary.title,
        slug=diary.slug,
        description=diary.description,
        cover_theme=diary.cover_theme,
        privacy=diary.privacy,
        status=diary.status,
        allow_anonymous=diary.allow_anonymous,
        requires_password=diary.requires_password,
        show_entries_publicly=diary.show_entries_publicly,
        moderation_enabled=diary.moderation_enabled,
        contribution_count=diary.contribution_count,
        created_at=diary.created_at,
        updated_at=diary.updated_at,
    )


def to_public_contribution(contribution: Contribution) -> ContributionPublic:
    sealed = is_sealed(contribution)
    return ContributionPublic(
        id=str(contribution.id),
        diary_id=str(contribution.diary_id),
        author_name=None if contribution.displayed_anonymously else contribution.author_name,
        relationship=contribution.relationship,
        signature=None if contribution.displayed_anonymously else contribution.signature,
        associated_memory_date=contribution.associated_memory_date,
        displayed_anonymously=contribution.displayed_anonymously,
        entry_type=contribution.entry_type,
        title=None if sealed else contribution.title,
        content=None if sealed else contribution.content,
        sealed=sealed,
        unlock_at=contribution.unlock_at,
        is_favourite=contribution.is_favourite,
        is_read=contribution.is_read,
        is_archived=contribution.is_archived,
        is_approved=contribution.is_approved,
        status=contribution.status,
        media_ids=[] if sealed else [str(media_id) for media_id in contribution.media_ids],
        created_at=contribution.created_at,
        updated_at=contribution.updated_at,
    )


def to_list_meta(page: int, per_page: int, total: int) -> PaginationMeta:
    return PaginationMeta(**pagination_meta(page, per_page, total))


# ---------------------------------------------------------------------------
# Diaries
# ---------------------------------------------------------------------------
@router.post(
    "",
    response_model=DiaryPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Create a diary",
)
async def create_diary(
    payload: DiaryCreate, user: CurrentUserDep, service: DiaryServiceDep
) -> DiaryPublic:
    diary = await service.create(user, payload)
    return to_public_diary(diary)


@router.get(
    "",
    response_model=DiaryListResponse,
    summary="List the diaries owned by the signed-in user",
)
async def list_diaries(
    user: CurrentUserDep,
    service: DiaryServiceDep,
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=50),
) -> DiaryListResponse:
    items, total, page, per_page = await service.list_owned(
        user, page=page, per_page=per_page
    )
    return DiaryListResponse(
        data=[to_public_diary(diary) for diary in items],
        meta=to_list_meta(page, per_page, total),
    )


@router.get(
    "/public/{slug}",
    response_model=DiaryPublic,
    summary="Read a shared diary by its public slug (signed-in readers)",
    responses={404: {"description": "Diary not found or not shared"}},
)
async def read_shared_diary(
    slug: str, user: CurrentUserDep, service: DiaryServiceDep
) -> DiaryPublic:
    diary = await service.get_by_slug_for_reader(slug, user)
    return to_public_diary(diary)


@router.get(
    "/{diary_id}",
    response_model=DiaryPublic,
    summary="Read one of your diaries",
    responses={404: {"description": "Diary not found"}},
)
async def read_diary(
    diary_id: str, user: CurrentUserDep, service: DiaryServiceDep
) -> DiaryPublic:
    diary = await service.get_owned(diary_id, user)
    return to_public_diary(diary)


@router.patch(
    "/{diary_id}",
    response_model=DiaryPublic,
    summary="Update one of your diaries",
)
async def update_diary(
    diary_id: str,
    payload: DiaryUpdate,
    user: CurrentUserDep,
    service: DiaryServiceDep,
) -> DiaryPublic:
    diary = await service.update(diary_id, user, payload)
    return to_public_diary(diary)


@router.delete(
    "/{diary_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a diary and its entries",
)
async def delete_diary(
    diary_id: str, user: CurrentUserDep, service: DiaryServiceDep
) -> Response:
    await service.delete(diary_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Owner-side contributions
# ---------------------------------------------------------------------------
@router.get(
    "/{diary_id}/contributions",
    response_model=ContributionListResponse,
    summary="List entries in your diary with filters",
)
async def list_contributions(
    diary_id: str,
    user: CurrentUserDep,
    diary_service: DiaryServiceDep,
    service: ContributionServiceDep,
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=50),
    q: str | None = Query(None, max_length=80, description="Search name or title"),
    relationship: str | None = Query(None, max_length=30),
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    anonymous_only: bool = False,
    favourites_only: bool = False,
    unread_only: bool = False,
    archived: bool | None = None,
    pending_only: bool = False,
) -> ContributionListResponse:
    diary = await diary_service.get_owned(diary_id, user)
    items, total, page, per_page = await service.list_for_diary(
        diary,
        user,
        page=page,
        per_page=per_page,
        search=q,
        relationship=relationship,
        date_from=date_from,
        date_to=date_to,
        anonymous_only=anonymous_only,
        favourites_only=favourites_only,
        unread_only=unread_only,
        archived=archived,
        pending_only=pending_only,
    )
    return ContributionListResponse(
        data=[to_public_contribution(item) for item in items],
        meta=to_list_meta(page, per_page, total),
    )


@router.patch(
    "/{diary_id}/contributions/{contribution_id}/flags",
    response_model=ContributionPublic,
    summary="Favourite, read, archive or approve an entry (diary owner only)",
)
async def update_contribution_flags(
    diary_id: str,
    contribution_id: str,
    payload: ContributionFlagsUpdate,
    user: CurrentUserDep,
    diary_service: DiaryServiceDep,
    service: ContributionServiceDep,
) -> ContributionPublic:
    diary = await diary_service.get_owned(diary_id, user)
    contribution = await service.update_flags(diary, contribution_id, user, payload)
    return to_public_contribution(contribution)


@router.patch(
    "/{diary_id}/contributions/{contribution_id}/status",
    response_model=ContributionPublic,
    summary="Hide or restore an entry (diary owner only)",
)
async def set_contribution_status(
    diary_id: str,
    contribution_id: str,
    payload: ContributionStatusUpdate,
    user: CurrentUserDep,
    diary_service: DiaryServiceDep,
    service: ContributionServiceDep,
) -> ContributionPublic:
    diary = await diary_service.get_owned(diary_id, user)
    contribution = await service.set_status(
        diary, contribution_id, user, payload.status
    )
    return to_public_contribution(contribution)


@router.delete(
    "/{diary_id}/contributions/{contribution_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove an entry (diary owner only)",
)
async def delete_contribution(
    diary_id: str,
    contribution_id: str,
    user: CurrentUserDep,
    diary_service: DiaryServiceDep,
    service: ContributionServiceDep,
) -> Response:
    diary = await diary_service.get_owned(diary_id, user)
    await service.delete(diary, contribution_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
