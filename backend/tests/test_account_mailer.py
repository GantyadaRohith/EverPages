"""Verification and reset email tests."""

from __future__ import annotations

import pytest

from app.core.config import settings
from app.models.documents import User
from app.services.account_mailer import AccountMailer


class FakeSender:
    def __init__(self, settings=None) -> None:
        self.sent: list[dict[str, str]] = []

    def send(self, *, to: str, subject: str, body: str) -> None:
        self.sent.append({"to": to, "subject": subject, "body": body})


def make_user() -> User:
    return User(
        email="mira@example.com",
        username="mira_writes",
        display_name="Mira",
        password_hash="hashed",
    )


@pytest.mark.asyncio
async def test_verification_email_has_a_working_frontend_link():
    sender = FakeSender()
    mailer = AccountMailer(sender, "https://everpages.example/")
    assert await mailer.send_verification(make_user(), "token-value") is True

    message = sender.sent[0]
    assert message["to"] == "mira@example.com"
    assert "verify" in message["subject"].lower()
    assert "https://everpages.example/verify-email?token=token-value" in message["body"]
    assert "24 hours" in message["body"]


@pytest.mark.asyncio
async def test_reset_email_expires_in_one_hour():
    sender = FakeSender()
    mailer = AccountMailer(sender, "https://everpages.example")
    assert await mailer.send_password_reset(make_user(), "reset-token") is True

    message = sender.sent[0]
    assert "reset" in message["subject"].lower()
    assert "https://everpages.example/reset-password?token=reset-token" in message["body"]
    assert "1 hour" in message["body"]


@pytest.mark.asyncio
async def test_missing_smtp_does_not_pretend_to_send():
    mailer = AccountMailer(None, "https://everpages.example")
    assert await mailer.send_verification(make_user(), "token-value") is False


@pytest.mark.asyncio
async def test_register_sends_a_verification_email(client, clean_test_db, monkeypatch):
    from app.api import deps

    sender = FakeSender()
    monkeypatch.setattr(deps, "SmtpEmailSender", lambda settings: sender)
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    monkeypatch.setattr(settings, "frontend_base_url", "https://everpages.example")

    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "mailer@example.com",
            "username": "mailer_writer",
            "display_name": "Mailer",
            "password": "mailer-passphrase-2026",
        },
    )
    assert response.status_code == 201, response.text
    assert len(sender.sent) == 1
    assert "https://everpages.example/verify-email?token=" in sender.sent[0]["body"]
