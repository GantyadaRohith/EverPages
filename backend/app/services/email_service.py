"""Email sending. SMTP only, so no vendor is required."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from app.core.config import Settings

logger = logging.getLogger(__name__)


class EmailSender(Protocol):
    """Anything that can deliver one plain-text email."""

    def send(self, *, to: str, subject: str, body: str) -> None: ...


class SmtpEmailSender:
    """Send mail through a standard SMTP server (STARTTLS)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def send(self, *, to: str, subject: str, body: str) -> None:
        settings = self._settings
        message = EmailMessage()
        message["From"] = settings.email_from
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)

        with smtplib.SMTP(
            settings.smtp_host, settings.smtp_port, timeout=20
        ) as client:
            if settings.smtp_use_tls:
                client.starttls()
            if settings.smtp_username and settings.smtp_password:
                client.login(settings.smtp_username, settings.smtp_password)
            client.send_message(message)


def build_email_sender(settings: Settings) -> EmailSender | None:
    """Return a sender when SMTP is configured, else None.

    None means "do not pretend to deliver": letters stay scheduled.
    """
    if not settings.email_configured:
        logger.warning(
            "email is not configured; scheduled letters will not be sent"
        )
        return None
    return SmtpEmailSender(settings)
