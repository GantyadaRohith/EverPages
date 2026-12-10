"""Scheduled work: send due letters and unlock due capsules."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from app.core.encryption import ContentCipher, ContentDecryptionError
from app.models.documents import Notification
from app.models.enums import LetterStatus, NotificationType
from app.repositories.capsules import CapsuleRepository
from app.repositories.letters import LetterRepository
from app.repositories.notifications import NotificationRepository
from app.services.content_crypto import letter_text
from app.services.email_service import EmailSender

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class DeliveryReport:
    letters_sent: int = 0
    letters_failed: int = 0
    letters_skipped: int = 0
    capsules_unlocked: int = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "letters_sent": self.letters_sent,
            "letters_failed": self.letters_failed,
            "letters_skipped": self.letters_skipped,
            "capsules_unlocked": self.capsules_unlocked,
        }


class DeliveryService:
    """One pass of scheduled work. Safe to run repeatedly."""

    def __init__(
        self,
        letters: LetterRepository,
        capsules: CapsuleRepository,
        notifications: NotificationRepository,
        sender: EmailSender | None,
        *,
        batch_size: int = 50,
    ) -> None:
        self._letters = letters
        self._capsules = capsules
        self._notifications = notifications
        self._sender = sender
        self._batch_size = batch_size

    async def process_due_letters(
        self, now: datetime | None = None, report: DeliveryReport | None = None
    ) -> DeliveryReport:
        report = report or DeliveryReport()
        moment = now or datetime.now(timezone.utc)
        due = await self._letters.find_due(moment, limit=self._batch_size)

        cipher = ContentCipher.from_settings()
        for letter in due:
            if self._sender is None or letter.id is None:
                # No provider: leave the letter scheduled so it can be sent later.
                report.letters_skipped += 1
                continue
            try:
                subject, body = letter_text(letter, cipher)
                await asyncio.to_thread(
                    self._sender.send,
                    to=str(letter.recipient_email),
                    subject=subject,
                    body=body,
                )
            except ContentDecryptionError:
                # Keep the letter scheduled. A wrong key must not destroy a
                # queued letter: fix the key and the next pass can send it.
                logger.error(
                    "letter text could not be decrypted",
                    extra={"letter_id": str(letter.id)},
                )
                await self._letters.update_by_id(
                    letter.id,
                    {
                        "last_error": "letter text could not be decrypted",
                        "updated_at": moment,
                    },
                )
                report.letters_failed += 1
                continue
            except Exception as exc:
                logger.error(
                    "letter delivery failed",
                    extra={"letter_id": str(letter.id), "error": str(exc)},
                )
                await self._letters.update_by_id(
                    letter.id,
                    {
                        "status": LetterStatus.FAILED,
                        "last_error": str(exc)[:500],
                        "updated_at": moment,
                    },
                )
                report.letters_failed += 1
                continue

            await self._letters.update_by_id(
                letter.id,
                {
                    "status": LetterStatus.DELIVERED,
                    "delivered_at": moment,
                    "last_error": None,
                    "updated_at": moment,
                },
            )
            report.letters_sent += 1

        return report

    async def unlock_due_capsules(self, now: datetime | None = None) -> int:
        moment = now or datetime.now(timezone.utc)
        due = await self._capsules.find_due(moment, limit=self._batch_size)
        unlocked = 0

        for capsule in due:
            if capsule.id is None:
                continue
            first_flip = await self._capsules.mark_unlocked(capsule.id, moment)
            if not first_flip:
                continue
            unlocked += 1
            await self._notifications.insert(
                Notification(
                    user_id=capsule.owner_id,
                    type=NotificationType.CAPSULE,
                    title="A capsule is ready to open",
                    body=f"“{capsule.title}” can be opened now.",
                    link="/capsules",
                )
            )
            logger.info("capsule unlocked", extra={"capsule_id": str(capsule.id)})

        return unlocked

    async def run_once(self, now: datetime | None = None) -> DeliveryReport:
        moment = now or datetime.now(timezone.utc)
        report = await self.process_due_letters(moment)
        report.capsules_unlocked = await self.unlock_due_capsules(moment)
        return report
