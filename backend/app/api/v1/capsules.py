"""Time capsule endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CapsuleServiceDep, CurrentUserDep, DiaryServiceDep
from app.core.encryption import ContentCipher
from app.models.documents import TimeCapsule
from app.schemas.capsule import CapsuleCreate, CapsuleListResponse, CapsulePublic
from app.schemas.common import PaginationMeta
from app.services.capsule_service import is_open
from app.services.content_crypto import capsule_content
from app.services.diary_service import pagination_meta

router = APIRouter(prefix="/capsules", tags=["Time capsules"])


def to_public(capsule: TimeCapsule, *, reveal: bool) -> CapsulePublic:
    open_now = is_open(capsule)
    return CapsulePublic(
        id=str(capsule.id),
        diary_id=str(capsule.diary_id),
        title=capsule.title,
        unlock_at=capsule.unlock_at,
        is_locked=not open_now,
        content=(
            capsule_content(capsule, ContentCipher.from_settings())
            if (reveal and open_now)
            else None
        ),
        created_at=capsule.created_at,
    )


@router.post(
    "",
    response_model=CapsulePublic,
    status_code=status.HTTP_201_CREATED,
    summary="Seal a note until a future date",
)
async def create_capsule(
    payload: CapsuleCreate,
    user: CurrentUserDep,
    diaries: DiaryServiceDep,
    service: CapsuleServiceDep,
) -> CapsulePublic:
    diary = await diaries.get_owned(payload.diary_id, user)
    capsule = await service.create(user, diary, payload)
    return to_public(capsule, reveal=True)


@router.get(
    "",
    response_model=CapsuleListResponse,
    summary="List your capsules. Contents stay sealed.",
)
async def list_capsules(
    user: CurrentUserDep,
    service: CapsuleServiceDep,
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=50),
) -> CapsuleListResponse:
    items, total, page, per_page = await service.list_owned(
        user, page=page, per_page=per_page
    )
    return CapsuleListResponse(
        data=[to_public(item, reveal=False) for item in items],
        meta=PaginationMeta(**pagination_meta(page, per_page, total)),
    )


@router.get(
    "/{capsule_id}",
    response_model=CapsulePublic,
    summary="Read a capsule. Content appears only after the unlock date.",
)
async def read_capsule(
    capsule_id: str, user: CurrentUserDep, service: CapsuleServiceDep
) -> CapsulePublic:
    capsule = await service.get_owned(capsule_id, user)
    return to_public(capsule, reveal=True)


@router.delete(
    "/{capsule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete one of your capsules",
)
async def delete_capsule(
    capsule_id: str, user: CurrentUserDep, service: CapsuleServiceDep
) -> Response:
    await service.delete(capsule_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
