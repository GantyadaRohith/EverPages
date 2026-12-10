"""Verification and password-reset email built on the SMTP sender."""

from __future__ import annotations

import asyncio
import logging
from urllib.parse import quote

from app.models.documents import User
from app.services.email_service import EmailSender

logger = logging.getLogger(__name__)


class AccountMailer:
    """Send account emails without pretending when SMTP is missing."""

    def __init__(self, sender: EmailSender | None, base_url: str) -> None:
        self._sender = sender
        self._base_url = base_url.rstrip("/")

    async def _send(self, *, to: str, subject: str, body: str) -> bool:
        if self._sender is None:
            logger.warning(
                "account email not sent because SMTP is not configured",
                extra={"subject": subject},
            )
            return False
        try:
            await asyncio.to_thread(
                self._sender.send, to=to, subject=subject, body=body
            )
            return True
        except Exception as exc:
            # A mail outage must not roll back the account or the token.
            logger.error("account email failed", extra={"error": str(exc)[:300]})
            return False

    async def send_verification(self, user: User, token: str) -> bool:
        link = f"{self._base_url}/verify-email?token={quote(token)}"
        body = (
            f"Hello {user.display_name},\n\n"
            "Welcome to EverPages. Open this link to verify your email address:\n\n"
            f"{link}\n\n"
            "The link works once and expires in 24 hours. If you did not create "
            "this account, you can ignore this message.\n"
        )
        return await self._send(
            to=str(user.email),
            subject="Verify your EverPages email",
            body=body,
        )

    async def send_password_reset(self, user: User, token: str) -> bool:
        link = f"{self._base_url}/reset-password?token={quote(token)}"
        body = (
            f"Hello {user.display_name},\n\n"
            "Someone asked to reset the password for this EverPages account. "
            "Open this link to choose a new one:\n\n"
            f"{link}\n\n"
            "The link works once and expires in 1 hour. If this was not you, "
            "ignore this message; your password stays the same.\n"
        )
        return await self._send(
            to=str(user.email),
            subject="Reset your EverPages password",
            body=body,
        )
