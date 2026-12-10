"""Password hashing (Argon2id) and opaque session token helpers."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Final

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
