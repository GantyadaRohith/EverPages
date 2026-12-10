"""AES-256-GCM envelopes for capsule and letter text at rest.

The key lives in the environment, never in MongoDB. Ciphertext uses a
versioned envelope:

    enc:v1:<key-id>:<base64url(nonce || ciphertext || tag)>

Additional authenticated data (AAD) binds each value to its collection,
document id and field, so ciphertext cannot be moved between records.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import logging
import os
import re
from typing import Final

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import Settings, settings

logger = logging.getLogger(__name__)

ENVELOPE_PREFIX: Final[str] = "enc:v1:"
KEY_BYTES: Final[int] = 32
NONCE_BYTES: Final[int] = 12
_TAG_BYTES: Final[int] = 16
_KEY_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
_DEV_KEY_LABEL: Final[bytes] = b"everpages:content-encryption:dev:v1"


class ContentEncryptionError(RuntimeError):
    """The content key is missing or invalid."""


class ContentDecryptionError(ContentEncryptionError):
    """A stored value cannot be decrypted with the active key."""


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def parse_content_key(value: str) -> bytes:
    """Accept a 64-character hex key or a base64/base64url key of 32 bytes."""
    text = value.strip()
    key: bytes | None = None
    if len(text) == 64:
        try:
            key = bytes.fromhex(text)
        except ValueError:
            key = None
    if key is None:
        try:
            key = _b64decode(text)
        except (ValueError, binascii.Error) as exc:
            raise ContentEncryptionError(
                "CONTENT_ENCRYPTION_KEY must be 32 bytes as hex or base64."
            ) from exc
    if len(key) != KEY_BYTES:
        raise ContentEncryptionError(
            "CONTENT_ENCRYPTION_KEY must decode to exactly 32 bytes."
        )
    return key


def parse_old_keys(value: str | None) -> dict[str, bytes]:
    """Parse CONTENT_ENCRYPTION_OLD_KEYS, a JSON object of key id to key."""
    if not value or not value.strip():
        return {}
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ContentEncryptionError(
            "CONTENT_ENCRYPTION_OLD_KEYS must be a JSON object of key id to key."
        ) from exc
    if not isinstance(parsed, dict):
        raise ContentEncryptionError(
            "CONTENT_ENCRYPTION_OLD_KEYS must be a JSON object of key id to key."
        )
    old_keys: dict[str, bytes] = {}
    for raw_id, raw_key in parsed.items():
        key_id = str(raw_id)
        if not _KEY_ID_PATTERN.match(key_id):
            raise ContentEncryptionError(
                "Each old key id must be 1-32 letters, digits, _ or -."
            )
        if not isinstance(raw_key, str):
            raise ContentEncryptionError(
                "Each old content key must be a string."
            )
        old_keys[key_id] = parse_content_key(raw_key)
    return old_keys


def envelope_key_id(value: str) -> str | None:
    """Return the key id from an envelope, or None if it is not encrypted."""
    if not value.startswith(ENVELOPE_PREFIX):
        return None
    parts = value.split(":", 3)
    if len(parts) != 4 or parts[1] != "v1":
        return None
    return parts[2]


def _resolve_key(config: Settings) -> bytes:
    if config.content_encryption_key:
        return parse_content_key(config.content_encryption_key)
    if config.app_env in {"production", "staging"}:
        raise ContentEncryptionError(
            "CONTENT_ENCRYPTION_KEY is required in production and staging."
        )
    # Local development and tests only. This is stable for one SECRET_KEY but
    # is not a substitute for a real key outside development.
    return hmac.new(
        config.secret_key.encode("utf-8"), _DEV_KEY_LABEL, hashlib.sha256
    ).digest()


class ContentCipher:
    """Encrypt with one active key and decrypt with active or old keys."""

    def __init__(
        self, key: bytes, key_id: str, old_keys: dict[str, bytes] | None = None
    ) -> None:
        if len(key) != KEY_BYTES:
            raise ContentEncryptionError("The content key must be 32 bytes.")
        if not _KEY_ID_PATTERN.match(key_id):
            raise ContentEncryptionError(
                "CONTENT_ENCRYPTION_KEY_ID must be 1-32 letters, digits, _ or -."
            )
        ring = {key_id: key}
        for old_id, old_key in (old_keys or {}).items():
            if not _KEY_ID_PATTERN.match(old_id):
                raise ContentEncryptionError(
                    "Each old key id must be 1-32 letters, digits, _ or -."
                )
            if len(old_key) != KEY_BYTES:
                raise ContentEncryptionError("Each old content key must be 32 bytes.")
            if old_id == key_id and old_key != key:
                raise ContentEncryptionError(
                    "An old key cannot reuse the active key id with another value."
                )
            ring[old_id] = old_key
        self._keys = ring
        self.key_id = key_id
        self.old_key_ids = tuple(sorted(set(ring) - {key_id}))

    @classmethod
    def from_settings(cls, config: Settings | None = None) -> "ContentCipher":
        active = config or settings
        return cls(
            _resolve_key(active),
            active.content_encryption_key_id,
            parse_old_keys(active.content_encryption_old_keys),
        )

    @classmethod
    def from_key(
        cls,
        value: str,
        key_id: str = "v1",
        old_keys: dict[str, str] | None = None,
    ) -> "ContentCipher":
        decoded_old = {
            old_id: parse_content_key(old_value)
            for old_id, old_value in (old_keys or {}).items()
        }
        return cls(parse_content_key(value), key_id, decoded_old)

    def _aad(
        self, collection: str, document_id: str, field: str, key_id: str
    ) -> bytes:
        return (
            f"everpages|content|v1|{collection}|{document_id}|{field}|{key_id}"
        ).encode("utf-8")

    def encrypt(
        self, plaintext: str, *, collection: str, document_id: str, field: str
    ) -> str:
        if not plaintext:
            raise ContentEncryptionError("Refusing to encrypt empty content.")
        nonce = os.urandom(NONCE_BYTES)
        ciphertext = AESGCM(self._keys[self.key_id]).encrypt(
            nonce,
            plaintext.encode("utf-8"),
            self._aad(collection, document_id, field, self.key_id),
        )
        return f"{ENVELOPE_PREFIX}{self.key_id}:{_b64encode(nonce + ciphertext)}"

    def decrypt(
        self, envelope: str, *, collection: str, document_id: str, field: str
    ) -> str:
        if not envelope.startswith(ENVELOPE_PREFIX):
            raise ContentDecryptionError("Stored content is not an encrypted value.")
        parts = envelope.split(":", 3)
        if len(parts) != 4:
            raise ContentDecryptionError("Stored content has a malformed envelope.")
        _, version, key_id, payload = parts
        if version != "v1":
            raise ContentDecryptionError("Stored content uses an unknown version.")
        key = self._keys.get(key_id)
        if key is None:
            raise ContentDecryptionError(
                "Stored content uses an encryption key id that is not configured."
            )
        try:
            raw = _b64decode(payload)
        except (ValueError, binascii.Error) as exc:
            raise ContentDecryptionError("Stored content is not valid base64.") from exc
        if len(raw) < NONCE_BYTES + _TAG_BYTES:
            raise ContentDecryptionError("Stored content is too short.")
        nonce, ciphertext = raw[:NONCE_BYTES], raw[NONCE_BYTES:]
        try:
            plaintext = AESGCM(key).decrypt(
                nonce,
                ciphertext,
                self._aad(collection, document_id, field, key_id),
            )
        except InvalidTag as exc:
            raise ContentDecryptionError(
                "Stored content failed authentication."
            ) from exc
        return plaintext.decode("utf-8")


def ensure_content_encryption_ready(config: Settings | None = None) -> ContentCipher:
    """Validate the key at startup. Production and staging must set one."""
    active = config or settings
    cipher = ContentCipher.from_settings(active)
    if active.content_encryption_key:
        logger.info(
            "content encryption ready",
            extra={
                "key_id": cipher.key_id,
                "old_key_ids": list(cipher.old_key_ids),
            },
        )
    else:
        logger.warning(
            "CONTENT_ENCRYPTION_KEY is not set; using a development-only key "
            "derived from SECRET_KEY",
            extra={"key_id": cipher.key_id},
        )
    return cipher
