"""Scheduled delivery tests: letters and capsule unlocks."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from bson import ObjectId

from app.core.encryption import ContentCipher
from app.database.collections import CollectionName
from app.models.documents import FutureLetter, TimeCapsule
from app.models.enums import LetterStatus
from app.repositories.capsules import CapsuleRepository
from app.repositories.letters import LetterRepository
from app.repositories.notifications import NotificationRepository
from app.services.content_crypto import encrypt_letter_text
from app.services.delivery_service import DeliveryService
from app.utils.datetime import to_object_id


class RecordingSender:
    def __init__(self, fail: bool = False) -> None:
        self.calls: list[dict[str, str]] = []
        self.fail = fail

    def send(self, *, to: str, subject: str, body: str) -> None:
        if self.fail:
            raise RuntimeError("SMTP refused the message")
        self.calls.append({"to": to, "subject": subject, "body": body})


def build_service(db_manager, sender, batch_size: int = 50) -> DeliveryService:
    return DeliveryService(
        letters=LetterRepository(db_manager.collection(CollectionName.FUTURE_LETTERS)),
        capsules=CapsuleRepository(db_manager.collection(CollectionName.TIME_CAPSULES)),
        notifications=NotificationRepository(
            db_manager.collection(CollectionName.NOTIFICATIONS)
        ),
        sender=sender,
        batch_size=batch_size,
    )


def past(minutes: int = 5) -> datetime:
    return datetime.now(timezone.utc) - timedelta(minutes=minutes)


def future(days: int = 5) -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=days)


async def insert_letter(db_manager, deliver_at: datetime) -> FutureLetter:
    repository = LetterRepository(db_manager.collection(CollectionName.FUTURE_LETTERS))
    return await repository.insert(
        FutureLetter(
            author_id=to_object_id("65f1c2a9b1a2c3d4e5f60718"),
            recipient_email="friend@example.com",
            subject="When the winter comes",
            body="I hope you are warm and well.",
            deliver_at=deliver_at,
        )
    )


async def insert_encrypted_letter(db_manager, deliver_at: datetime) -> FutureLetter:
    document_id = ObjectId()
    subject, body = encrypt_letter_text(
        ContentCipher.from_settings(),
        document_id,
        "When the winter comes",
        "I hope you are warm and well.",
    )
    repository = LetterRepository(db_manager.collection(CollectionName.FUTURE_LETTERS))
    return await repository.insert(
        FutureLetter(
            id=document_id,
            author_id=to_object_id("65f1c2a9b1a2c3d4e5f60718"),
            recipient_email="friend@example.com",
            subject=None,
            body=None,
            subject_ciphertext=subject,
            body_ciphertext=body,
            deliver_at=deliver_at,
        )
    )


async def insert_capsule(db_manager, unlock_at: datetime) -> TimeCapsule:
    repository = CapsuleRepository(db_manager.collection(CollectionName.TIME_CAPSULES))
    return await repository.insert(
        TimeCapsule(
            owner_id=to_object_id("65f1c2a9b1a2c3d4e5f60718"),
            diary_id=to_object_id("65f1c2a9b1a2c3d4e5f60719"),
            title="Open when you miss home",
            content="The kitchen always smelled of cardamom.",
            unlock_at=unlock_at,
        )
    )


@pytest.mark.asyncio
async def test_due_letter_is_sent_and_marked_delivered(clean_test_db, db_manager):
    letter = await insert_letter(db_manager, past())
    sender = RecordingSender()
    service = build_service(db_manager, sender)

    report = await service.process_due_letters()

    assert report.letters_sent == 1
    assert sender.calls == [
        {
            "to": "friend@example.com",
            "subject": "When the winter comes",
            "body": "I hope you are warm and well.",
        }
    ]
    stored = await db_manager.collection(CollectionName.FUTURE_LETTERS).find_one(
        {"_id": letter.id}
    )
    assert stored is not None
    assert stored["status"] == LetterStatus.DELIVERED
    assert stored["delivered_at"] is not None


@pytest.mark.asyncio
async def test_encrypted_letter_is_decrypted_for_delivery(clean_test_db, db_manager):
    await insert_encrypted_letter(db_manager, past())
    sender = RecordingSender()
    service = build_service(db_manager, sender)

    report = await service.process_due_letters()

    assert report.letters_sent == 1
    assert sender.calls[0]["subject"] == "When the winter comes"
    assert sender.calls[0]["body"] == "I hope you are warm and well."


@pytest.mark.asyncio
async def test_wrong_key_leaves_letter_scheduled(clean_test_db, db_manager):
    document_id = ObjectId()
    wrong = ContentCipher.from_key(
        "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA", "test-v1"
    )
    subject, body = encrypt_letter_text(
        wrong, document_id, "A secret", "A secret body"
    )
    repository = LetterRepository(db_manager.collection(CollectionName.FUTURE_LETTERS))
    letter = await repository.insert(
        FutureLetter(
            id=document_id,
            author_id=to_object_id("65f1c2a9b1a2c3d4e5f60718"),
            recipient_email="friend@example.com",
            subject=None,
            body=None,
            subject_ciphertext=subject,
            body_ciphertext=body,
            deliver_at=past(),
        )
    )
    sender = RecordingSender()
    service = build_service(db_manager, sender)

    report = await service.process_due_letters()

    assert report.letters_failed == 1
    assert sender.calls == []
    stored = await db_manager.collection(CollectionName.FUTURE_LETTERS).find_one(
        {"_id": letter.id}
    )
    assert stored is not None
    assert stored["status"] == LetterStatus.SCHEDULED
    assert stored["last_error"] == "letter text could not be decrypted"


@pytest.mark.asyncio
async def test_future_letter_is_not_sent(clean_test_db, db_manager):
    await insert_letter(db_manager, future())
    sender = RecordingSender()
    service = build_service(db_manager, sender)

    report = await service.process_due_letters()

    assert report.letters_sent == 0
    assert sender.calls == []


@pytest.mark.asyncio
async def test_without_email_provider_letters_stay_scheduled(clean_test_db, db_manager):
    letter = await insert_letter(db_manager, past())
    service = build_service(db_manager, sender=None)

    report = await service.process_due_letters()

    assert report.letters_skipped == 1
    stored = await db_manager.collection(CollectionName.FUTURE_LETTERS).find_one(
        {"_id": letter.id}
    )
    assert stored is not None
    assert stored["status"] == LetterStatus.SCHEDULED


@pytest.mark.asyncio
async def test_failed_send_marks_letter_failed(clean_test_db, db_manager):
    letter = await insert_letter(db_manager, past())
    service = build_service(db_manager, RecordingSender(fail=True))

    report = await service.process_due_letters()

    assert report.letters_failed == 1
    stored = await db_manager.collection(CollectionName.FUTURE_LETTERS).find_one(
        {"_id": letter.id}
    )
    assert stored is not None
    assert stored["status"] == LetterStatus.FAILED
    assert "SMTP refused" in stored["last_error"]


@pytest.mark.asyncio
async def test_capsule_unlocks_once_and_notifies(clean_test_db, db_manager):
    capsule = await insert_capsule(db_manager, past())
    service = build_service(db_manager, sender=None)

    first = await service.unlock_due_capsules()
    second = await service.unlock_due_capsules()

    assert first == 1
    assert second == 0
    stored = await db_manager.collection(CollectionName.TIME_CAPSULES).find_one(
        {"_id": capsule.id}
    )
    assert stored is not None and stored["is_unlocked"] is True

    notifications = await db_manager.collection(CollectionName.NOTIFICATIONS).count_documents(
        {}
    )
    assert notifications == 1


@pytest.mark.asyncio
async def test_run_once_handles_both_jobs(clean_test_db, db_manager):
    await insert_letter(db_manager, past())
    await insert_capsule(db_manager, past())
    service = build_service(db_manager, RecordingSender())

    report = await service.run_once()

    assert report.as_dict() == {
        "letters_sent": 1,
        "letters_failed": 0,
        "letters_skipped": 0,
        "capsules_unlocked": 1,
    }


@pytest.mark.asyncio
async def test_future_capsule_stays_sealed(clean_test_db, db_manager):
    await insert_capsule(db_manager, future())
    service = build_service(db_manager, sender=None)

    assert await service.unlock_due_capsules() == 0
