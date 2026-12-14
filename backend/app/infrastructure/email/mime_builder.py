"""
Email MIME Builder
===================
Builds the RFC 2822 message shared by the SMTP and Gmail API transports.
"""
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.domain.protocols.email_service import EmailMessage


def build_mime(
    message: EmailMessage,
    from_name: str,
    from_address: str,
    include_bcc_header: bool = False,
) -> MIMEMultipart:
    """Build a MIME message from an EmailMessage value object."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = message.subject
    msg["From"] = f"{from_name} <{from_address}>"
    msg["To"] = ", ".join(message.to)

    if message.cc:
        msg["Cc"] = ", ".join(message.cc)
    if include_bcc_header and message.bcc:
        msg["Bcc"] = ", ".join(message.bcc)

    if message.plain_body:
        msg.attach(MIMEText(message.plain_body, "plain"))
    msg.attach(MIMEText(message.html_body, "html"))

    return msg
