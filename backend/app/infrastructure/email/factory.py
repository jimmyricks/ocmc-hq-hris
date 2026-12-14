"""
Email Service Factory
======================
Selects the outbound email transport from EMAIL_TRANSPORT.
"""
from app.core.config import settings
from app.domain.protocols.email_service import EmailServiceProtocol
from app.infrastructure.email.gmail_api_service import GmailApiEmailService
from app.infrastructure.email.smtp_service import SmtpEmailService


def build_email_service() -> EmailServiceProtocol:
    if settings.EMAIL_TRANSPORT == "gmail_api":
        return GmailApiEmailService()
    return SmtpEmailService()
