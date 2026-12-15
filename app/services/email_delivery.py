"""Server-side email delivery boundary for Phase 16C.

The default delivery mode is ``mock`` so local development and tests cannot
accidentally send messages. SMTP is deliberately configuration-only and is
not enabled by this phase.
"""

from __future__ import annotations

from dataclasses import dataclass
from email.message import EmailMessage
from smtplib import SMTP, SMTP_SSL
from ssl import create_default_context

from app.config import Settings


class EmailDeliveryError(RuntimeError):
    """Raised when a configured delivery provider cannot accept a message."""


@dataclass(frozen=True)
class AuthEmail:
    recipient: str
    subject: str
    text: str
    html: str


class MockEmailDelivery:
    """No-network delivery used for local development and automated tests."""

    def send(self, message: AuthEmail) -> None:
        del message


class SmtpEmailDelivery:
    def __init__(self, settings: Settings):
        import os

        host = os.getenv("AUTH_SMTP_HOST", "").strip()
        username = os.getenv("AUTH_SMTP_USERNAME", "").strip()
        password = os.getenv("AUTH_SMTP_PASSWORD", "")
        port = int(os.getenv("AUTH_SMTP_PORT", "587"))
        if not host or not username or not password:
            raise EmailDeliveryError("smtp_configuration_missing")
        self.host, self.username, self.password, self.port = host, username, password, port
        self.sender = settings.auth_email_from
        self.ssl = os.getenv("AUTH_SMTP_SSL", "false").lower() in {"1", "true", "yes", "on"}

    def send(self, message: AuthEmail) -> None:
        email = EmailMessage()
        email["From"] = self.sender
        email["To"] = message.recipient
        email["Subject"] = message.subject
        email.set_content(message.text)
        email.add_alternative(message.html, subtype="html")
        context = create_default_context()
        try:
            if self.ssl:
                with SMTP_SSL(self.host, self.port, context=context, timeout=10) as client:
                    client.login(self.username, self.password)
                    client.send_message(email)
            else:
                with SMTP(self.host, self.port, timeout=10) as client:
                    client.starttls(context=context)
                    client.login(self.username, self.password)
                    client.send_message(email)
        except Exception as exc:  # pragma: no cover - provider-specific network behavior
            raise EmailDeliveryError("smtp_delivery_failed") from exc


def build_email_delivery(settings: Settings):
    if settings.auth_email_delivery == "mock":
        return MockEmailDelivery()
    if settings.auth_email_delivery == "smtp":
        return SmtpEmailDelivery(settings)
    raise EmailDeliveryError("unsupported_delivery_mode")
