"""Read and write capsule and letter text through the content cipher."""

from __future__ import annotations

from bson import ObjectId

from app.core.encryption import ContentDecryptionError, ContentCipher
from app.database.collections import CollectionName
from app.models.documents import FutureLetter, TimeCapsule

CAPSULE_COLLECTION = CollectionName.TIME_CAPSULES.value
LETTER_COLLECTION = CollectionName.FUTURE_LETTERS.value


def encrypt_capsule_content(
    cipher: ContentCipher, document_id: ObjectId, content: str
) -> str:
    return cipher.encrypt(
        content,
        collection=CAPSULE_COLLECTION,
        document_id=str(document_id),
        field="content",
    )


def capsule_content(capsule: TimeCapsule, cipher: ContentCipher) -> str:
    """Return plaintext for an old plaintext row or a new encrypted row."""
    if capsule.content_ciphertext:
        if capsule.id is None:
            raise ContentDecryptionError("Capsule has no id for decryption.")
        return cipher.decrypt(
            capsule.content_ciphertext,
            collection=CAPSULE_COLLECTION,
            document_id=str(capsule.id),
            field="content",
        )
    if capsule.content is None:
        raise ContentDecryptionError("Capsule has no stored content.")
    return capsule.content


def encrypt_letter_text(
    cipher: ContentCipher, document_id: ObjectId, subject: str, body: str
) -> tuple[str, str]:
    return (
        cipher.encrypt(
            subject,
            collection=LETTER_COLLECTION,
            document_id=str(document_id),
            field="subject",
        ),
        cipher.encrypt(
            body,
            collection=LETTER_COLLECTION,
            document_id=str(document_id),
            field="body",
        ),
    )


def letter_text(letter: FutureLetter, cipher: ContentCipher) -> tuple[str, str]:
    """Return (subject, body) for an old plaintext row or a new encrypted row."""
    if letter.id is None:
        raise ContentDecryptionError("Letter has no id for decryption.")
    if letter.subject_ciphertext:
        subject = cipher.decrypt(
            letter.subject_ciphertext,
            collection=LETTER_COLLECTION,
            document_id=str(letter.id),
            field="subject",
        )
    elif letter.subject is not None:
        subject = letter.subject
    else:
        raise ContentDecryptionError("Letter has no stored subject.")

    if letter.body_ciphertext:
        body = cipher.decrypt(
            letter.body_ciphertext,
            collection=LETTER_COLLECTION,
            document_id=str(letter.id),
            field="body",
        )
    elif letter.body is not None:
        body = letter.body
    else:
        raise ContentDecryptionError("Letter has no stored body.")
    return subject, body
