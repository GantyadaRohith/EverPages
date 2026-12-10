"""Tests for Argon2id hashing and token helpers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.core.security import (
    constant_time_compare,
    generate_session_token,
    hash_password,
    hash_token,
    needs_rehash,
    session_expiry,
    verify_password,
)


def test_hash_is_argon2id_and_salted():
    first = hash_password("correct horse battery staple")
    second = hash_password("correct horse battery staple")

    assert first.startswith("$argon2id$")
    assert first != second, "each hash must use a unique salt"


def test_verify_password_accepts_correct_password():
    hashed = hash_password("s3cret-passphrase")
    assert verify_password("s3cret-passphrase", hashed) is True


def test_verify_password_rejects_wrong_or_malformed_hash():
    hashed = hash_password("s3cret-passphrase")
    assert verify_password("wrong-password", hashed) is False
    assert verify_password("s3cret-passphrase", "not-a-hash") is False


def test_needs_rehash_false_for_current_parameters():
    assert needs_rehash(hash_password("another-passphrase")) is False
    assert needs_rehash("garbage") is True


def test_tokens_are_unique_and_hashed_deterministically():
    token = generate_session_token()
    assert len(token) >= 60
    assert hash_token(token) == hash_token(token)
    assert hash_token(token) != token


def test_constant_time_compare():
    assert constant_time_compare("abc", "abc") is True
    assert constant_time_compare("abc", "abd") is False


def test_session_expiry_is_in_the_future_and_utc():
    expiry = session_expiry(ttl_hours=2)
    assert expiry.tzinfo == timezone.utc
    assert datetime.now(timezone.utc) < expiry <= datetime.now(timezone.utc) + timedelta(hours=3)
