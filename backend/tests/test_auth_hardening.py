"""Login throttling, token logging and the scheduler trigger."""

from __future__ import annotations

import logging

import pytest

from app.api.v1.auth import _log_token_in_development
from app.core.config import settings
from app.core.security import constant_time_compare, hmac_hex

OWNER = {
    "email": "owner@example.com",
    "username": "owner_writer",
    "display_name": "Owner",
    "password": "owner-passphrase-2026",
}


@pytest.mark.asyncio
async def test_login_failures_are_rate_limited(client, clean_test_db):
    await client.post("/api/v1/auth/register", json=OWNER)
    client.cookies.clear()

    for _ in range(5):
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": OWNER["email"], "password": "wrong-password"},
        )
        assert response.status_code == 401

    blocked = await client.post(
        "/api/v1/auth/login",
        json={"email": OWNER["email"], "password": "wrong-password"},
    )
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"]

    # A correct password is also blocked while the window is full.
    correct = await client.post(
        "/api/v1/auth/login",
        json={"email": OWNER["email"], "password": OWNER["password"]},
    )
    assert correct.status_code == 429


def _logged_tokens(caplog) -> list[str]:
    return [str(record.token) for record in caplog.records if getattr(record, "token", None)]


def test_tokens_are_not_logged_in_production(monkeypatch, caplog):
    monkeypatch.setattr(settings, "app_env", "production")
    with caplog.at_level(logging.WARNING):
        _log_token_in_development("super-secret-token", "email_verification")
    assert "super-secret-token" not in _logged_tokens(caplog)


def test_tokens_are_logged_in_development(monkeypatch, caplog):
    monkeypatch.setattr(settings, "app_env", "development")
    with caplog.at_level(logging.WARNING):
        _log_token_in_development("dev-token-value", "password_reset")
    assert "dev-token-value" in _logged_tokens(caplog)


@pytest.mark.asyncio
async def test_scheduler_trigger_requires_the_configured_token(
    client, clean_test_db, monkeypatch
):
    monkeypatch.setattr(settings, "scheduler_token", "scheduler-secret")

    missing = await client.post("/api/v1/internal/run-scheduler")
    assert missing.status_code == 401

    wrong = await client.post(
        "/api/v1/internal/run-scheduler", headers={"X-Scheduler-Token": "nope"}
    )
    assert wrong.status_code == 401

    allowed = await client.post(
        "/api/v1/internal/run-scheduler",
        headers={"X-Scheduler-Token": "scheduler-secret"},
    )
    assert allowed.status_code == 200, allowed.text
    assert set(allowed.json()) == {
        "letters_sent",
        "letters_failed",
        "letters_skipped",
        "capsules_unlocked",
    }


@pytest.mark.asyncio
async def test_scheduler_trigger_is_disabled_without_a_token(
    client, clean_test_db, monkeypatch
):
    monkeypatch.setattr(settings, "scheduler_token", None)
    response = await client.post(
        "/api/v1/internal/run-scheduler", headers={"X-Scheduler-Token": "anything"}
    )
    assert response.status_code == 503


def test_hmac_helpers_separate_purposes():
    first = hmac_hex("127.0.0.1", "abuse:ip")
    second = hmac_hex("127.0.0.1", "abuse:user-agent")
    assert len(first) == 64
    assert first != second
    assert constant_time_compare(first, first) is True
    assert first != "127.0.0.1"
