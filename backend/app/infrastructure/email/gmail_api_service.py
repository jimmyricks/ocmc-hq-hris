"""
Gmail API Email Service
========================
Sends email over HTTPS (port 443) through the Gmail API. Used when the host
blocks outbound SMTP ports. Implements EmailServiceProtocol.
"""
import base64
import logging

import httpx

from app.core.config import settings
from app.domain.protocols.email_service import EmailMessage, EmailResult
from app.infrastructure.email.mime_builder import build_mime

logger = logging.getLogger(__name__)

TOKEN_URL = "https://oauth2.googleapis.com/token"
SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"


class GmailApiEmailService:
    """Sends email via the Gmail API using a refresh-token OAuth grant."""

    def _is_configured(self) -> bool:
        return all([
            settings.GMAIL_OAUTH_CLIENT_ID,
            settings.GMAIL_OAUTH_CLIENT_SECRET,
            settings.GMAIL_OAUTH_REFRESH_TOKEN,
            settings.EMAIL_FROM_ADDRESS,
        ])

    async def _access_token(self, client: httpx.AsyncClient) -> str:
        response = await client.post(
            TOKEN_URL,
            data={
                "client_id": settings.GMAIL_OAUTH_CLIENT_ID,
                "client_secret": settings.GMAIL_OAUTH_CLIENT_SECRET,
                "refresh_token": settings.GMAIL_OAUTH_REFRESH_TOKEN,
                "grant_type": "refresh_token",
            },
        )
        response.raise_for_status()
        return response.json()["access_token"]

    async def send(self, message: EmailMessage) -> EmailResult:
        """Send a single email via the Gmail API."""
        if not settings.EMAIL_ENABLED:
            return EmailResult(success=False, message="Email sending is disabled")
        if not self._is_configured():
            return EmailResult(success=False, message="Gmail API OAuth settings are not fully configured")

        recipients = [*message.to, *(message.cc or []), *(message.bcc or [])]
        mime = build_mime(message, settings.EMAIL_FROM_NAME, settings.EMAIL_FROM_ADDRESS, include_bcc_header=True)
        raw = base64.urlsafe_b64encode(mime.as_bytes()).decode("ascii")

        try:
            async with httpx.AsyncClient(timeout=settings.SMTP_TIMEOUT_SECONDS) as client:
                token = await self._access_token(client)
                response = await client.post(
                    SEND_URL,
                    json={"raw": raw},
                    headers={"Authorization": f"Bearer {token}"},
                )
                response.raise_for_status()
            logger.info("Email sent to %s via Gmail API: %s", recipients, message.subject)
            return EmailResult(
                success=True,
                message=f"Email sent to {len(recipients)} recipient(s)",
                recipient_count=len(recipients),
            )
        except httpx.HTTPError as e:
            logger.error("Failed to send email to %s via Gmail API: %s", recipients, str(e))
            return EmailResult(success=False, message=f"Gmail API error: {str(e)}")

    async def send_bulk(self, messages: list[EmailMessage]) -> list[EmailResult]:
        """Send multiple emails. Each is sent independently."""
        return [await self.send(msg) for msg in messages]
