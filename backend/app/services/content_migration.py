"""One-way, idempotent migration from plaintext to encrypted content.

Old rows stay readable without this migration. Run it once after the new code
is deployed and `CONTENT_ENCRYPTION_KEY` is set. Each row is updated only after
the new ciphertext decrypts back to the same plaintext.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

from app.core.encryption import (
    ContentCipher,
    ContentDecryptionError,
    envelope_key_id,
)
from app.database.collections import CollectionName
from app.services.content_crypto import (
    CAPSULE_COLLECTION,
    LETTER_COLLECTION,
    encrypt_capsule_content,
    encrypt_letter_text,
)

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ContentMigrationReport:
    capsules_encrypted: int = 0
    letters_encrypted: int = 0
    capsules_reencrypted: int = 0
    letters_reencrypted: int = 0
    already_encrypted: int = 0
    failed: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "capsules_encrypted": self.capsules_encrypted,
            "letters_encrypted": self.letters_encrypted,
            "capsules_reencrypted": self.capsules_reencrypted,
            "letters_reencrypted": self.letters_reencrypted,
            "already_encrypted": self.already_encrypted,
            "failed": len(self.failed),
        }


async def reencrypt_existing_content(
    db: AsyncDatabase[Any],
    cipher: ContentCipher,
    *,
    dry_run: bool = False,
    report: ContentMigrationReport | None = None,
) -> ContentMigrationReport:
    """Move ciphertext from old keys to the active key.

    Old keys must still be in CONTENT_ENCRYPTION_OLD_KEYS. The active key and
    id are used for every new value. A row is skipped when it already uses the
    active key. Updates compare the old ciphertext first, so a concurrent write
    is not overwritten.
    """
    result = report or ContentMigrationReport()
    active = cipher.key_id

    capsules = db[CAPSULE_COLLECTION]
    async for document in capsules.find({"content_ciphertext": {"$exists": True}}):
        document_id = str(document["_id"])
        stored = document.get("content_ciphertext")
        if not isinstance(stored, str):
            result.failed.append(f"capsule:{document_id}:invalid-ciphertext")
            continue
        key_id = envelope_key_id(stored)
        if key_id == active:
            continue
        if key_id is None or key_id not in cipher.old_key_ids:
            result.failed.append(f"capsule:{document_id}:unknown-key")
            continue
        try:
            plaintext = cipher.decrypt(
                stored,
                collection=CAPSULE_COLLECTION,
                document_id=document_id,
                field="content",
            )
            updated = cipher.encrypt(
                plaintext,
                collection=CAPSULE_COLLECTION,
                document_id=document_id,
                field="content",
            )
            _verify(
                updated,
                plaintext,
                collection=CAPSULE_COLLECTION,
                document_id=document_id,
                field="content",
                cipher=cipher,
            )
            if not dry_run:
                write = await capsules.update_one(
                    {"_id": document["_id"], "content_ciphertext": stored},
                    {"$set": {"content_ciphertext": updated}},
                )
                if write.modified_count != 1:
                    result.failed.append(f"capsule:{document_id}:conflict")
                    continue
            result.capsules_reencrypted += 1
        except Exception as exc:
            logger.error(
                "capsule content re-encryption failed",
                extra={"capsule_id": document_id, "error": str(exc)},
            )
            result.failed.append(f"capsule:{document_id}")

    letters = db[LETTER_COLLECTION]
    async for document in letters.find(
        {
            "$or": [
                {"subject_ciphertext": {"$exists": True}},
                {"body_ciphertext": {"$exists": True}},
            ]
        }
    ):
        document_id = str(document["_id"])
        changes: dict[str, str] = {}
        try:
            for field in ("subject", "body"):
                key = f"{field}_ciphertext"
                stored = document.get(key)
                if stored is None:
                    continue
                if not isinstance(stored, str):
                    raise ContentDecryptionError(f"{key} is not a string")
                key_id = envelope_key_id(stored)
                if key_id == active:
                    continue
                if key_id is None or key_id not in cipher.old_key_ids:
                    raise ContentDecryptionError(f"{key} uses an unknown key id")
                plaintext = cipher.decrypt(
                    stored,
                    collection=LETTER_COLLECTION,
                    document_id=document_id,
                    field=field,
                )
                updated = cipher.encrypt(
                    plaintext,
                    collection=LETTER_COLLECTION,
                    document_id=document_id,
                    field=field,
                )
                _verify(
                    updated,
                    plaintext,
                    collection=LETTER_COLLECTION,
                    document_id=document_id,
                    field=field,
                    cipher=cipher,
                )
                changes[key] = updated
            if not changes:
                continue
            if not dry_run:
                filters: dict[str, Any] = {"_id": document["_id"]}
                for field in ("subject", "body"):
                    old_key = f"{field}_ciphertext"
                    if old_key in changes:
                        filters[old_key] = document[old_key]
                write = await letters.update_one(
                    filters, {"$set": changes}
                )
                if write.modified_count != 1:
                    result.failed.append(f"letter:{document_id}:conflict")
                    continue
            result.letters_reencrypted += 1
        except Exception as exc:
            logger.error(
                "letter content re-encryption failed",
                extra={"letter_id": document_id, "error": str(exc)},
            )
            result.failed.append(f"letter:{document_id}")

    return result


def _verify(value: str, plaintext: str, *, collection: str, document_id: str, field: str, cipher: ContentCipher) -> None:
    check = cipher.decrypt(
        value, collection=collection, document_id=document_id, field=field
    )
    if check != plaintext:
        raise ContentDecryptionError("Ciphertext round-trip check failed.")


async def encrypt_existing_content(
    db: AsyncDatabase[Any],
    cipher: ContentCipher,
    *,
    dry_run: bool = False,
    report: ContentMigrationReport | None = None,
) -> ContentMigrationReport:
    """Encrypt plaintext capsule and letter fields. Safe to run many times."""
    report = report or ContentMigrationReport()

    capsules = db[CAPSULE_COLLECTION]
    async for document in capsules.find({"content": {"$exists": True}}):
        document_id = str(document["_id"])
        if document.get("content_ciphertext"):
            report.already_encrypted += 1
            continue
        plaintext = document.get("content")
        if not isinstance(plaintext, str) or not plaintext:
            continue
        try:
            ciphertext = encrypt_capsule_content(cipher, document["_id"], plaintext)
            _verify(
                ciphertext,
                plaintext,
                collection=CAPSULE_COLLECTION,
                document_id=document_id,
                field="content",
                cipher=cipher,
            )
            if not dry_run:
                result = await capsules.update_one(
                    {"_id": document["_id"], "content": plaintext},
                    {
                        "$set": {"content_ciphertext": ciphertext},
                        "$unset": {"content": ""},
                    },
                )
                if result.modified_count != 1:
                    report.failed.append(f"capsule:{document_id}:conflict")
                    continue
            report.capsules_encrypted += 1
        except Exception as exc:
            logger.error(
                "capsule content migration failed",
                extra={"capsule_id": document_id, "error": str(exc)},
            )
            report.failed.append(f"capsule:{document_id}")

    letters = db[LETTER_COLLECTION]
    async for document in letters.find(
        {"$or": [{"subject": {"$exists": True}}, {"body": {"$exists": True}}]}
    ):
        document_id = str(document["_id"])
        subject = document.get("subject")
        body = document.get("body")
        has_subject = isinstance(subject, str) and bool(subject)
        has_body = isinstance(body, str) and bool(body)
        if not has_subject and not has_body:
            if document.get("subject_ciphertext") or document.get("body_ciphertext"):
                report.already_encrypted += 1
            continue
        if has_subject and document.get("subject_ciphertext"):
            has_subject = False
        if has_body and document.get("body_ciphertext"):
            has_body = False
        if not has_subject and not has_body:
            report.already_encrypted += 1
            continue
        try:
            changes: dict[str, str] = {}
            if has_subject and subject:
                stored_subject = cipher.encrypt(
                    subject,
                    collection=LETTER_COLLECTION,
                    document_id=document_id,
                    field="subject",
                )
                _verify(
                    stored_subject,
                    subject,
                    collection=LETTER_COLLECTION,
                    document_id=document_id,
                    field="subject",
                    cipher=cipher,
                )
                changes["subject_ciphertext"] = stored_subject
            if has_body and body:
                stored_body = cipher.encrypt(
                    body,
                    collection=LETTER_COLLECTION,
                    document_id=document_id,
                    field="body",
                )
                _verify(
                    stored_body,
                    body,
                    collection=LETTER_COLLECTION,
                    document_id=document_id,
                    field="body",
                    cipher=cipher,
                )
                changes["body_ciphertext"] = stored_body
            if not changes:
                report.already_encrypted += 1
                continue
            if not dry_run:
                update: dict[str, Any] = {"$set": changes}
                unset: dict[str, str] = {}
                if "subject_ciphertext" in changes:
                    unset["subject"] = ""
                if "body_ciphertext" in changes:
                    unset["body"] = ""
                update["$unset"] = unset
                result = await letters.update_one(
                    {"_id": document["_id"]}, update
                )
                if result.modified_count != 1:
                    report.failed.append(f"letter:{document_id}:conflict")
                    continue
            report.letters_encrypted += 1
        except Exception as exc:
            logger.error(
                "letter content migration failed",
                extra={"letter_id": document_id, "error": str(exc)},
            )
            report.failed.append(f"letter:{document_id}")

    return report
