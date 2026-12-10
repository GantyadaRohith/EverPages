"""Build the delivery service from current settings (used by the cron script)."""

from __future__ import annotations

from app.core.config import Settings
from app.database.manager import DatabaseManager
from app.database.collections import CollectionName
from app.repositories.capsules import CapsuleRepository
from app.repositories.letters import LetterRepository
from app.repositories.notifications import NotificationRepository
from app.services.delivery_service import DeliveryService
from app.services.email_service import build_email_sender


def build_delivery_service(
    manager: DatabaseManager, settings: Settings
) -> DeliveryService:
    return DeliveryService(
        letters=LetterRepository(manager.collection(CollectionName.FUTURE_LETTERS)),
        capsules=CapsuleRepository(manager.collection(CollectionName.TIME_CAPSULES)),
        notifications=NotificationRepository(
            manager.collection(CollectionName.NOTIFICATIONS)
        ),
        sender=build_email_sender(settings),
        batch_size=settings.scheduler_batch_size,
    )
