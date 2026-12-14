"""Create an invite-only registration invitation and print its link.

Usage:
    python -m scripts.create_registration_invite
    python -m scripts.create_registration_invite user@example.com
"""
import argparse
import asyncio

from app.application.services.registration_service import RegistrationService
from app.core.config import settings
from app.core.database import async_session_maker


def _register_url(token: str) -> str:
    return f"{settings.PUBLIC_APP_URL.rstrip('/')}/register#token={token}"


async def main() -> int:
    parser = argparse.ArgumentParser(description="Create an OC HQ registration invitation")
    parser.add_argument("email", nargs="?", default=None)
    args = parser.parse_args()

    async with async_session_maker() as db:
        result = await RegistrationService(db).create_invitation(args.email)
    print(_register_url(result.token))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
