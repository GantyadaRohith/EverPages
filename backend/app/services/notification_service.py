"""Per-user notification rules."""

from __future__ import annotations

from datetime import datetime, timezone

from app.core.exceptions import NotFoundError
from app.models.documents import Notification, User
from app.repositories.notifications import NotificationRepository
from app.services.diary_service import DEFAULT_PER_PAGE, clamp_pagination


class NotificationService:
    def __init__(self, notifications: NotificationRepository) -> None:
        self._notifications = notifications

    async def list_owned(
        self, user: User, *, page: int = 1, per_page: int = DEFAULT_PER_PAGE
    ) -> tuple[list[Notification], int, int, int, int]:
        page, per_page = clamp_pagination(page, per_page)
        items = await self._notifications.list_for_user(
            user.id, limit=per_page, skip=(page - 1) * per_page
        )
        total = await self._notifications.count({"user_id": user.id})
        unread = await self._notifications.count_unread(user.id)
        return items, total, page, per_page, unread

    async def unread_count(self, user: User) -> int:
        return await self._notifications.count_unread(user.id)

    async def get_owned(self, notification_id: str, user: User) -> Notification:
        notification = await self._notifications.find_by_id(notification_id)
        if notification is None or notification.user_id != user.id:
            raise NotFoundError("Notification not found.")
        return notification

    async def mark_read(self, notification_id: str, user: User) -> Notification:
        notification = await self.get_owned(notification_id, user)
        if notification.read_at is not None:
            return notification
        updated = await self._notifications.update_by_id(
            notification.id, {"read_at": datetime.now(timezone.utc)}
        )
        if updated is None:
            raise NotFoundError("Notification not found.")
        return updated

    async def mark_all_read(self, user: User) -> int:
        return await self._notifications.mark_all_read(user.id)

    async def delete(self, notification_id: str, user: User) -> None:
        notification = await self.get_owned(notification_id, user)
        if notification.id is not None:
            await self._notifications.delete_by_id(notification.id)
