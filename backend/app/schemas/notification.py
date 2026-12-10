"""Notification wire models."""

from __future__ import annotations

from datetime import datetime

from app.models.base import EverPagesBaseModel
from app.models.enums import NotificationType
from app.schemas.common import PaginationMeta


class NotificationPublic(EverPagesBaseModel):
    id: str
    type: NotificationType
    title: str
    body: str
    link: str | None = None
    read_at: datetime | None = None
    created_at: datetime


class NotificationListResponse(EverPagesBaseModel):
    data: list[NotificationPublic]
    meta: PaginationMeta
    unread_count: int


class UnreadCountResponse(EverPagesBaseModel):
    unread_count: int
