"""Create an invite-only registration invitation.

Usage:
    python -m scripts.create_registration_invite user@example.com
    python -m scripts.create_registration_invite user@example.com --send
"""
import argparse
import asyncio
import sys

from app.application.services.registration_service import RegistrationEmailError, RegistrationService
from app.core.config import settings
from app.core.database import async_session_maker
from app.infrastructure.email.factory import build_email_service
from app.infrastructure.email.template_renderer import JinjaEmailTemplateRenderer


def _register_url(token: str) -> str:
    return f"{settings.PUBLIC_APP_URL.rstrip('/')}/register#token={token}"


async def main() -> int:
    parser = argparse.ArgumentParser(description="Create an OC HQ registration invitation")
    parser.add_argument("email", nargs="?", default=None)
    parser.add_argument("--send", action="store_true", help="send the invitation email")
    parser.add_argument("--print-link", action="store_true", help="print the raw invitation link even when sending")
    args = parser.parse_args()

    async with async_session_maker() as db:
        service = RegistrationService(db, build_email_service(), JinjaEmailTemplateRenderer())
        result = await service.create_invitation(args.email)
        if args.send:
            if not result.invite.email:
                print("Cannot --send an invitation with no email; share the printed link instead.", file=sys.stderr)
                print(_register_url(result.token))
                return 1
            try:
                await service.send_invitation(result.invite, result.token)
            except RegistrationEmailError as exc:
                print(f"Invitation created, but email sending failed: {exc}", file=sys.stderr)
                return 1
            print(f"Invitation created for {result.invite.email} and email sent.")
            if args.print_link:
                print(_register_url(result.token))
        else:
            print(_register_url(result.token))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
