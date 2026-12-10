"""Migration from legacy plaintext capsules and letters to encrypted fields."""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId

from app.core.encryption import ContentCipher
from app.database.collections import CollectionName
from app.models.documents import FutureLetter, TimeCapsule
from app.repositories.capsules import CapsuleRepository
from app.repositories.letters import LetterRepository
from app.services.content_migration import (
    encrypt_existing_content,
    reencrypt_existing_content,
)

OLD_KEY = base64.urlsafe_b64encode(b"a" * 32).decode("ascii")
NEW_KEY = base64.urlsafe_b64encode(b"b" * 32).decode("ascii")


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


async def insert_old_key_content(db_manager):
    now = datetime.now(timezone.utc)
    old = ContentCipher.from_key(OLD_KEY, "old-v1")
    capsule_id = ObjectId()
    letter_id = ObjectId()
    capsules = CapsuleRepository(
        db_manager.collection(CollectionName.TIME_CAPSULES)
    )
    letters = LetterRepository(db_manager.collection(CollectionName.FUTURE_LETTERS))
    await capsules.insert(
        TimeCapsule(
            id=capsule_id,
            owner_id=ObjectId(),
            diary_id=ObjectId(),
            title="Old key capsule",
            content_ciphertext=old.encrypt(
                "Old key capsule words.",
                collection=CollectionName.TIME_CAPSULES.value,
                document_id=str(capsule_id),
                field="content",
            ),
            unlock_at=now + timedelta(days=30),
        )
    )
    await letters.insert(
        FutureLetter(
            id=letter_id,
            author_id=ObjectId(),
            recipient_email="friend@example.com",
            subject_ciphertext=old.encrypt(
                "Old key subject",
                collection=CollectionName.FUTURE_LETTERS.value,
                document_id=str(letter_id),
                field="subject",
            ),
            body_ciphertext=old.encrypt(
                "Old key letter words.",
                collection=CollectionName.FUTURE_LETTERS.value,
                document_id=str(letter_id),
                field="body",
            ),
            deliver_at=now + timedelta(days=30),
        )
    )
    return capsule_id, letter_id


@pytest.mark.asyncio
async def test_reencrypt_moves_old_key_values_to_active_key(
    clean_test_db, db_manager
):
    capsule_id, letter_id = await insert_old_key_content(db_manager)
    active = ContentCipher.from_key(NEW_KEY, "new-v1", old_keys={"old-v1": OLD_KEY})
    db = db_manager.database

    report = await reencrypt_existing_content(db, active)

    assert report.capsules_reencrypted == 1
    assert report.letters_reencrypted == 1
    assert report.failed == []

    stored_capsule = await db[CollectionName.TIME_CAPSULES].find_one(
        {"_id": capsule_id}
    )
    stored_letter = await db[CollectionName.FUTURE_LETTERS].find_one(
        {"_id": letter_id}
    )
    assert stored_capsule is not None
    assert stored_letter is not None
    assert stored_capsule["content_ciphertext"].startswith("enc:v1:new-v1:")
    assert stored_letter["subject_ciphertext"].startswith("enc:v1:new-v1:")
    assert stored_letter["body_ciphertext"].startswith("enc:v1:new-v1:")
    assert (
        active.decrypt(
            stored_capsule["content_ciphertext"],
            collection=CollectionName.TIME_CAPSULES.value,
            document_id=str(capsule_id),
            field="content",
        )
        == "Old key capsule words."
    )

    second = await reencrypt_existing_content(db, active)
    assert second.capsules_reencrypted == 0
    assert second.letters_reencrypted == 0
    assert second.failed == []


@pytest.mark.asyncio
async def test_reencrypt_reports_unknown_old_key(clean_test_db, db_manager):
    capsule_id, letter_id = await insert_old_key_content(db_manager)
    active = ContentCipher.from_key(NEW_KEY, "new-v1")

    report = await reencrypt_existing_content(db_manager.database, active)

    assert report.capsules_reencrypted == 0
    assert report.letters_reencrypted == 0
    assert any(item.startswith(f"capsule:{capsule_id}") for item in report.failed)
    assert any(item.startswith(f"letter:{letter_id}") for item in report.failed)
    stored = await db_manager.database[CollectionName.TIME_CAPSULES].find_one(
        {"_id": capsule_id}
    )
    assert stored is not None
    assert stored["content_ciphertext"].startswith("enc:v1:old-v1:")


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
