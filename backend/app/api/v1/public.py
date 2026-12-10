"""Public guest endpoints. No session cookie is required."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.api.deps import PublicDiaryServiceDep
from app.core.config import settings
from app.core.exceptions import PayloadTooLargeError
from app.models.documents import Contribution
from app.schemas.auth import MessageResponse
from app.schemas.common import PaginationMeta
from app.schemas.public import (
    DiaryUnlockRequest,
    PublicContributionResponse,
    PublicContributionSubmit,
    PublicDiaryInfo,
    PublicEntry,
    PublicEntryListResponse,
)
from app.services.diary_service import pagination_meta
from app.services.public_service import BOOK_ACCESS_COOKIE

router = APIRouter(prefix="/public", tags=["Public guest flow"])


async def limit_body_size(request: Request) -> None:
    """Reject a clearly oversized JSON body for the guest endpoint."""
    raw = request.headers.get("content-length")
    if raw is None:
        return
    try:
        length = int(raw)
    except ValueError:
        return
    if length > settings.max_public_body_bytes:
        raise PayloadTooLargeError("The entry is too large. Keep it under 5000 characters.")


def _access_cookie(request: Request) -> str | None:
    return request.cookies.get(BOOK_ACCESS_COOKIE)


@router.get(
    "/diaries/{slug}",
    response_model=PublicDiaryInfo,
    summary="Open a shared book",
    responses={401: {"description": "The book needs its password"}, 404: {"description": "Book not found"}},
)
async def read_public_diary(
    slug: str, request: Request, service: PublicDiaryServiceDep
) -> PublicDiaryInfo:
    info, _ = await service.get_info(slug, _access_cookie(request))
    return info


@router.post(
    "/diaries/{slug}/unlock",
    response_model=MessageResponse,
    summary="Unlock a password-protected book",
)
async def unlock_public_diary(
    slug: str,
    payload: DiaryUnlockRequest,
    request: Request,
    response: Response,
    service: PublicDiaryServiceDep,
) -> MessageResponse:
    from app.utils.request import client_ip

    token, _ = await service.unlock(
        slug,
        payload.password,
        ip=client_ip(request, settings.trusted_proxy_hops),
    )
    response.set_cookie(
        key=BOOK_ACCESS_COOKIE,
        value=token,
        max_age=settings.public_access_token_ttl_hours * 3600,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite,
        path="/",
    )
    return MessageResponse(message="The book is open. You can write now.")


@router.post(
    "/diaries/{slug}/contributions",
    response_model=PublicContributionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Leave a memory in a book",
    dependencies=[Depends(limit_body_size)],
)
async def submit_public_contribution(
    slug: str,
    payload: PublicContributionSubmit,
    request: Request,
    service: PublicDiaryServiceDep,
) -> PublicContributionResponse:
    from app.utils.request import client_ip

    _, pending = await service.submit(
        slug,
        payload,
        ip=client_ip(request, settings.trusted_proxy_hops),
        user_agent=request.headers.get("user-agent", ""),
        access_token=_access_cookie(request),
    )
    return PublicContributionResponse(status="received", pending_approval=pending)


def _to_public_entry(contribution: Contribution) -> PublicEntry:
    return PublicEntry(
        contributor_name=contribution.author_name,
        relationship=contribution.relationship,
        message_title=contribution.title,
        message_content=contribution.content,
        signature=contribution.signature,
        associated_memory_date=contribution.associated_memory_date,
        created_at=contribution.created_at,
    )


@router.get(
    "/diaries/{slug}/contributions",
    response_model=PublicEntryListResponse,
    summary="Read approved public entries",
)
async def list_public_contributions(
    slug: str,
    request: Request,
    service: PublicDiaryServiceDep,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
) -> PublicEntryListResponse:
    items, total, page, per_page = await service.list_public(
        slug, _access_cookie(request), page=page, per_page=per_page
    )
    return PublicEntryListResponse(
        data=[_to_public_entry(item) for item in items],
        meta=PaginationMeta(**pagination_meta(page, per_page, total)),
    )

