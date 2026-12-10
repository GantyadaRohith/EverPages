"""Password hashing (Argon2id) and opaque session token helpers."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Final

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from argon2.low_level import Type

from app.core.config import settings

_SESSION_TOKEN_BYTES: Final[int] = 48
_VERIFICATION_TOKEN_BYTES: Final[int] = 32


def _build_hasher() -> PasswordHasher:
    return PasswordHasher(
        time_cost=settings.argon2_time_cost,
        memory_cost=settings.argon2_memory_cost,
        parallelism=settings.argon2_parallelism,
        hash_len=32,
        salt_len=16,
        type=Type.ID,  # Argon2id
    )


_hasher = _build_hasher()


def hash_password(password: str) -> str:
    """Return an Argon2id hash for ``password``."""
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Check ``password`` against a stored Argon2id hash. Never raises."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """True when the stored hash uses outdated Argon2 parameters."""
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


# ---------------------------------------------------------------------------
# Opaque tokens
# ---------------------------------------------------------------------------
# Only token *hashes* are stored in MongoDB, so a database leak does not
# expose usable session or verification tokens.

def generate_token(n_bytes: int = _SESSION_TOKEN_BYTES) -> str:
    """Return a URL-safe random token."""
    return secrets.token_urlsafe(n_bytes)


def generate_session_token() -> str:
    return generate_token(_SESSION_TOKEN_BYTES)


def generate_verification_token() -> str:
    return generate_token(_VERIFICATION_TOKEN_BYTES)


def hash_token(token: str) -> str:
    """Return the SHA-256 hex digest used as the stored token identifier."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def constant_time_compare(left: str, right: str) -> bool:
    """Compare two strings without leaking timing information."""
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def session_expiry(ttl_hours: int | None = None) -> datetime:
    """UTC expiry timestamp for a new session."""
    hours = ttl_hours if ttl_hours is not None else settings.session_ttl_hours
    return datetime.now(timezone.utc) + timedelta(hours=hours)


# ---------------------------------------------------------------------------
# Derived keys and signed short-lived tokens
# ---------------------------------------------------------------------------
def derived_key(label: str) -> bytes:
    """Derive a purpose-bound key from ``SECRET_KEY`` with HMAC-SHA256."""
    return hmac.new(
        settings.secret_key.encode("utf-8"), label.encode("utf-8"), hashlib.sha256
    ).digest()


def hmac_hex(value: str, label: str) -> str:
    """Keyed hash for abuse metadata. The raw value is never stored."""
    return hmac.new(derived_key(label), value.encode("utf-8"), hashlib.sha256).hexdigest()


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def sign_payload(payload: dict[str, Any], purpose: str) -> str:
    """Return ``body.signature`` for a small JSON payload."""
    body = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = _b64encode(
        hmac.new(derived_key(f"signed:{purpose}"), body.encode("ascii"), hashlib.sha256).digest()
    )
    return f"{body}.{signature}"


def read_signed_payload(token: str, purpose: str) -> dict[str, Any] | None:
    """Verify a signed payload. Returns None for tampered or malformed tokens."""
    try:
        body, signature = token.split(".", 1)
    except ValueError:
        return None
    expected = _b64encode(
        hmac.new(derived_key(f"signed:{purpose}"), body.encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(signature, expected):
        return None
    try:
        decoded = json.loads(_b64decode(body))
    except (ValueError, json.JSONDecodeError):
        return None
    return decoded if isinstance(decoded, dict) else None


def make_public_access_token(slug: str, ttl_hours: int | None = None) -> str:
    """Short-lived token that grants access to one diary slug."""
    hours = ttl_hours if ttl_hours is not None else settings.public_access_token_ttl_hours
    expires = datetime.now(timezone.utc) + timedelta(hours=hours)
    return sign_payload(
        {"kind": "book_access", "slug": slug, "exp": int(expires.timestamp())},
        "public_access",
    )


def verify_public_access_token(token: str | None, slug: str) -> bool:
    if not token:
        return False
    payload = read_signed_payload(token, "public_access")
    if payload is None or payload.get("kind") != "book_access":
        return False
    if payload.get("slug") != slug:
        return False
    try:
        expires = int(payload.get("exp", 0))
    except (TypeError, ValueError):
        return False
    return expires > int(datetime.now(timezone.utc).timestamp())


def make_form_token(slug: str) -> str:
    """Signed issue time for the guest form (minimum fill time and age)."""
    return sign_payload(
        {"kind": "guest_form", "slug": slug, "iat": int(datetime.now(timezone.utc).timestamp())},
        "guest_form",
    )


def read_form_token(token: str, slug: str) -> datetime | None:
    """Return the issue time when the token is valid for this slug."""
    payload = read_signed_payload(token, "guest_form")
    if payload is None or payload.get("kind") != "guest_form":
        return None
    if payload.get("slug") != slug:
        return None
    try:
        issued = int(payload["iat"])
    except (KeyError, TypeError, ValueError):
        return None
    return datetime.fromtimestamp(issued, tz=timezone.utc)
