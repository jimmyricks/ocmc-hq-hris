"""SMTP service transport configuration tests."""

import pytest

from app.core.config import settings
from app.domain.protocols.email_service import EmailMessage
from app.infrastructure.email.smtp_service import SmtpEmailService

pytestmark = pytest.mark.asyncio


async def test_blank_credentials_use_an_unauthenticated_relay(monkeypatch):
    captured = {}

    async def fake_send(*args, **kwargs):
        captured.update(kwargs)
        return {"message": "sent"}

    monkeypatch.setattr(settings, "EMAIL_ENABLED", True)
    monkeypatch.setattr(settings, "SMTP_USERNAME", "")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "")
    monkeypatch.setattr(settings, "EMAIL_FROM_ADDRESS", "no-reply@example.com")
    monkeypatch.setattr("app.infrastructure.email.smtp_service.aiosmtplib.send", fake_send)

    service = SmtpEmailService(host="127.0.0.1", port=1025, use_tls=False)
    result = await service.send(
        EmailMessage(
            to=["user@example.com"],
            subject="Test",
            html_body="<p>Test</p>",
            plain_body="Test",
        )
    )

    assert result.success is True
    assert captured["username"] is None
    assert captured["password"] is None
    assert captured["start_tls"] is False
    assert captured["hostname"] == "127.0.0.1"
    assert captured["port"] == 1025
