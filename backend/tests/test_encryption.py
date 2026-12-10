"""AES-GCM content encryption tests."""

from __future__ import annotations

import base64

import pytest

from app.core.encryption import (
    ContentCipher,
    ContentDecryptionError,
    ContentEncryptionError,
    parse_content_key,
)

KEY = base64.urlsafe_b64encode(b"test-content-key-32-bytes-long!!").decode("ascii")


def test_round_trip() -> None:
    cipher = ContentCipher.from_key(KEY, "test-v1")
    envelope = cipher.encrypt(
        "The kitchen smelled of cardamom.",
        collection="time_capsules",
        document_id="65f1c2a9b1a2c3d4e5f60718",
        field="content",
    )

    assert envelope.startswith("enc:v1:test-v1:")
    assert "cardamom" not in envelope
    assert (
        cipher.decrypt(
            envelope,
            collection="time_capsules",
            document_id="65f1c2a9b1a2c3d4e5f60718",
            field="content",
        )
        == "The kitchen smelled of cardamom."
    )


def test_ciphertext_is_bound_to_the_document_and_field() -> None:
    cipher = ContentCipher.from_key(KEY, "test-v1")
    envelope = cipher.encrypt(
        "Private words",
        collection="future_letters",
        document_id="65f1c2a9b1a2c3d4e5f60718",
        field="body",
    )

    with pytest.raises(ContentDecryptionError):
        cipher.decrypt(
            envelope,
            collection="future_letters",
            document_id="65f1c2a9b1a2c3d4e5f60719",
            field="body",
        )
    with pytest.raises(ContentDecryptionError):
        cipher.decrypt(
            envelope,
            collection="future_letters",
            document_id="65f1c2a9b1a2c3d4e5f60718",
            field="subject",
        )


def test_tampered_ciphertext_fails() -> None:
    cipher = ContentCipher.from_key(KEY, "test-v1")
    envelope = cipher.encrypt(
        "Private words",
        collection="time_capsules",
        document_id="65f1c2a9b1a2c3d4e5f60718",
        field="content",
    )
    tampered = envelope[:-2] + ("AA" if not envelope.endswith("AA") else "BB")

    with pytest.raises(ContentDecryptionError):
        cipher.decrypt(
            tampered,
            collection="time_capsules",
            document_id="65f1c2a9b1a2c3d4e5f60718",
            field="content",
        )


def test_other_key_id_is_refused() -> None:
    old = ContentCipher.from_key(KEY, "old-v1")
    new = ContentCipher.from_key(KEY, "new-v1")
    envelope = old.encrypt(
        "Private words",
        collection="time_capsules",
        document_id="65f1c2a9b1a2c3d4e5f60718",
        field="content",
    )

    with pytest.raises(ContentDecryptionError):
        new.decrypt(
            envelope,
            collection="time_capsules",
            document_id="65f1c2a9b1a2c3d4e5f60718",
            field="content",
        )


def test_key_must_be_32_bytes() -> None:
    with pytest.raises(ContentEncryptionError):
        parse_content_key("too-short")
