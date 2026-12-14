"""Gmail API email transport tests (HTTP is mocked; no network calls)."""

import base64
import json
from email import message_from_bytes

import httpx
import pytest

from app.core.config import settings
from app.domain.protocols.email_service import EmailMessage
from app.infrastructure.email import gmail_api_service
from app.infrastructure.email.factory import build_email_service
from app.infrastructure.email.gmail_api_service import SEND_URL, TOKEN_URL, GmailApiEmailService

pytestmark = pytest.mark.asyncio


@pytest.fixture
def gmail_settings(monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_ENABLED", True)
    monkeypatch.setattr(settings, "EMAIL_FROM_ADDRESS", "sender@gmail.com")
    monkeypatch.setattr(settings, "EMAIL_FROM_NAME", "OC HQ")
    monkeypatch.setattr(settings, "GMAIL_OAUTH_CLIENT_ID", "client-id")
    monkeypatch.setattr(settings, "GMAIL_OAUTH_CLIENT_SECRET", "client-secret")
    monkeypatch.setattr(settings, "GMAIL_OAUTH_REFRESH_TOKEN", "refresh-token")


def _use_handler(monkeypatch, handler):
    real_client = httpx.AsyncClient

    def client_factory(**kwargs):
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(gmail_api_service.httpx, "AsyncClient", client_factory)


def _message():
    return EmailMessage(
        to=["to@example.com"],
        cc=["cc@example.com"],
        bcc=["bcc@example.com"],
        subject="Test",
        html_body="<p>Test</p>",
        plain_body="Test",
    )


async def test_sends_raw_message_with_access_token(monkeypatch, gmail_settings):
    sent = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == TOKEN_URL:
            form = dict(part.split("=", 1) for part in request.content.decode().split("&"))
            assert form["grant_type"] == "refresh_token"
            return httpx.Response(200, json={"access_token": "access-token"})
        assert str(request.url) == SEND_URL
        assert request.headers["Authorization"] == "Bearer access-token"
        sent.update(json.loads(request.content))
        return httpx.Response(200, json={"id": "msg-1"})

    _use_handler(monkeypatch, handler)
    result = await GmailApiEmailService().send(_message())

    assert result.success is True
    assert result.recipient_count == 3
    mime = message_from_bytes(base64.urlsafe_b64decode(sent["raw"]))
    assert mime["To"] == "to@example.com"
    assert mime["Cc"] == "cc@example.com"
    assert mime["Bcc"] == "bcc@example.com"
    assert mime["From"] == "OC HQ <sender@gmail.com>"
    assert mime["Subject"] == "Test"


async def test_reports_failure_when_gmail_rejects_request(monkeypatch, gmail_settings):
    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == TOKEN_URL:
            return httpx.Response(200, json={"access_token": "access-token"})
        return httpx.Response(403, json={"error": {"message": "Forbidden"}})

    _use_handler(monkeypatch, handler)
    result = await GmailApiEmailService().send(_message())

    assert result.success is False
    assert result.message.startswith("Gmail API error")


async def test_refuses_to_send_without_oauth_settings(monkeypatch, gmail_settings):
    monkeypatch.setattr(settings, "GMAIL_OAUTH_REFRESH_TOKEN", None)

    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("no HTTP call expected")

    _use_handler(monkeypatch, handler)
    result = await GmailApiEmailService().send(_message())

    assert result.success is False


async def test_factory_selects_transport(monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_TRANSPORT", "gmail_api")
    assert isinstance(build_email_service(), GmailApiEmailService)
    monkeypatch.setattr(settings, "EMAIL_TRANSPORT", "smtp")
    assert type(build_email_service()).__name__ == "SmtpEmailService"
