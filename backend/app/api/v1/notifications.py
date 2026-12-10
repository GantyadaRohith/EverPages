"""In-app notification endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUserDep, NotificationServiceDep
from app.models.documents import Notification
from app.schemas.common import PaginationMeta
from app.schemas.notification import (
    NotificationListResponse,
    NotificationPublic,
    UnreadCountResponse,
)
from app.services.diary_service import pagination_meta

router = APIRouter(prefix="/notifications", tags=["Notifications"])


def to_public(notification: Notification) -> NotificationPublic:
    return NotificationPublic(
        id=str(notification.id),
        type=notification.type,
        title=notification.title,
        body=notification.body,
        link=notification.link,
        read_at=notification.read_at,
        created_at=notification.created_at,
    )


@router.get(
    "",
    response_model=NotificationListResponse,
    summary="List your notifications",
)
async def list_notifications(
    user: CurrentUserDep,
    service: NotificationServiceDep,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
) -> NotificationListResponse:
    items, total, page, per_page, unread = await service.list_owned(
        user, page=page, per_page=per_page
    )
    return NotificationListResponse(
        data=[to_public(item) for item in items],
        meta=PaginationMeta(**pagination_meta(page, per_page, total)),
        unread_count=unread,
    )


@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
    summary="Return the number of unread notifications",
)
async def unread_count(
    user: CurrentUserDep, service: NotificationServiceDep
) -> UnreadCountResponse:
    return UnreadCountResponse(unread_count=await service.unread_count(user))


@router.post(
    "/read-all",
    response_model=UnreadCountResponse,
    summary="Mark every notification as read",
)
async def mark_all_read(
    user: CurrentUserDep, service: NotificationServiceDep
) -> UnreadCountResponse:
    await service.mark_all_read(user)
    return UnreadCountResponse(unread_count=0)


@router.post(
    "/{notification_id}/read",
    response_model=NotificationPublic,
    summary="Mark one notification as read",
)
async def mark_read(
    notification_id: str,
    user: CurrentUserDep,
    service: NotificationServiceDep,
) -> NotificationPublic:
    return to_public(await service.mark_read(notification_id, user))


@router.delete(
    "/{notification_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete one notification",
)
async def delete_notification(
    notification_id: str,
    user: CurrentUserDep,
    service: NotificationServiceDep,
) -> Response:
    await service.delete(notification_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
