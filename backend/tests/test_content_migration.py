"""Migration from legacy plaintext capsules and letters to encrypted fields."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId

from app.core.encryption import ContentCipher
from app.database.collections import CollectionName
from app.models.documents import FutureLetter, TimeCapsule
from app.repositories.capsules import CapsuleRepository
from app.repositories.letters import LetterRepository
from app.services.content_migration import encrypt_existing_content


async def insert_plaintext(db_manager):
    now = datetime.now(timezone.utc)
    capsules = CapsuleRepository(
        db_manager.collection(CollectionName.TIME_CAPSULES)
    )
    letters = LetterRepository(db_manager.collection(CollectionName.FUTURE_LETTERS))
    capsule = await capsules.insert(
        TimeCapsule(
            owner_id=ObjectId(),
            diary_id=ObjectId(),
            title="Old capsule",
            content="Old capsule words.",
            unlock_at=now + timedelta(days=30),
        )
    )
    letter = await letters.insert(
        FutureLetter(
            author_id=ObjectId(),
            recipient_email="friend@example.com",
            subject="Old subject",
            body="Old letter words.",
            deliver_at=now + timedelta(days=30),
        )
    )
    return capsule, letter


@pytest.mark.asyncio
async def test_migration_encrypts_plaintext_and_is_idempotent(
    clean_test_db, db_manager
):
    capsule, letter = await insert_plaintext(db_manager)
    cipher = ContentCipher.from_settings()
    db = db_manager.database

    report = await encrypt_existing_content(db, cipher)

    assert report.capsules_encrypted == 1
    assert report.letters_encrypted == 1
    assert report.failed == []

    stored_capsule = await db[CollectionName.TIME_CAPSULES].find_one(
        {"_id": capsule.id}
    )
    assert stored_capsule is not None
    assert "content" not in stored_capsule
    assert stored_capsule["content_ciphertext"].startswith("enc:v1:")
    assert (
        cipher.decrypt(
            stored_capsule["content_ciphertext"],
            collection=CollectionName.TIME_CAPSULES.value,
            document_id=str(capsule.id),
            field="content",
        )
        == "Old capsule words."
    )

    stored_letter = await db[CollectionName.FUTURE_LETTERS].find_one(
        {"_id": letter.id}
    )
    assert stored_letter is not None
    assert "subject" not in stored_letter and "body" not in stored_letter
    assert stored_letter["subject_ciphertext"].startswith("enc:v1:")
    assert (
        cipher.decrypt(
            stored_letter["body_ciphertext"],
            collection=CollectionName.FUTURE_LETTERS.value,
            document_id=str(letter.id),
            field="body",
        )
        == "Old letter words."
    )

    second = await encrypt_existing_content(db, cipher)
    assert second.capsules_encrypted == 0
    assert second.letters_encrypted == 0
    assert second.failed == []


@pytest.mark.asyncio
async def test_dry_run_writes_nothing(clean_test_db, db_manager):
    capsule, letter = await insert_plaintext(db_manager)
    db = db_manager.database

    report = await encrypt_existing_content(
        db, ContentCipher.from_settings(), dry_run=True
    )

    assert report.capsules_encrypted == 1
    assert report.letters_encrypted == 1
    stored_capsule = await db[CollectionName.TIME_CAPSULES].find_one(
        {"_id": capsule.id}
    )
    stored_letter = await db[CollectionName.FUTURE_LETTERS].find_one(
        {"_id": letter.id}
    )
    assert stored_capsule is not None and stored_capsule["content"] == "Old capsule words."
    assert stored_letter is not None and stored_letter["body"] == "Old letter words."
