"""Seed the dev quick-login persona accounts and align the admin password.

The login page's quick-login buttons (dev builds only) sign in as these
accounts with PUBLIC_DEV_QUICK_LOGIN_PASSWORD. Run from backend/:

    .venv/bin/python scripts/seed_quick_login_users.py

The password comes from QUICK_LOGIN_PASSWORD, else PUBLIC_DEV_QUICK_LOGIN_PASSWORD
in frontend/.env.local. The same password is set on the `admin` account so the
Administrator quick-login button works too. Idempotent: existing users get their
password and role refreshed. Department membership is not seeded because users are no longer assigned to departments.
"""

import asyncio
import os
import re
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.orm import selectinload  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.framework.models.auth import Role, User  # noqa: E402
from app.core.loader import load_modules  # noqa: E402
from app.core.roles import RoleCode  # noqa: E402
from app.core.security import hash_password  # noqa: E402

# (username, display name, role code). Personas are department-flavored for
# quick-login recognition only; users are not assigned to departments.
PERSONAS = [
    ("hr.admin", "HR Admin", RoleCode.HR),
    ("supervisor.oneheart", "Roxanne", RoleCode.PROJECT_MANAGER),
    ("employee.oneheart.1", "Iven", RoleCode.EMPLOYEE),
    ("employee.oneheart.2", "Earl", RoleCode.EMPLOYEE),
    ("supervisor.fourthstreet", "Jen", RoleCode.PROJECT_MANAGER),
    ("employee.fourthstreet.1", "Jim", RoleCode.EMPLOYEE),
    ("employee.fourthstreet.2", "Employee 2", RoleCode.EMPLOYEE),
    ("supervisor.occlothing", "Supervisor", RoleCode.PROJECT_MANAGER),
    ("employee.occlothing.1", "Employee 1", RoleCode.EMPLOYEE),
    ("employee.occlothing.2", "Employee 2", RoleCode.EMPLOYEE),
    ("supervisor.bahandi", "Kenneth", RoleCode.PROJECT_MANAGER),
    ("employee.bahandi.1", "Lorenz", RoleCode.EMPLOYEE),
    ("employee.bahandi.2", "Jhason", RoleCode.EMPLOYEE),
]


def _quick_login_password() -> str:
    password = os.environ.get("QUICK_LOGIN_PASSWORD")
    if password:
        return password
    env_file = BACKEND_ROOT.parent / "frontend" / ".env.local"
    if env_file.exists():
        match = re.search(
            r"^PUBLIC_DEV_QUICK_LOGIN_PASSWORD=(.*)$",
            env_file.read_text(),
            re.MULTILINE,
        )
        if match:
            return match.group(1).strip().strip('"').strip("'")
    raise SystemExit(
        "Set QUICK_LOGIN_PASSWORD or PUBLIC_DEV_QUICK_LOGIN_PASSWORD in frontend/.env.local"
    )


async def _ensure_user(
    db: AsyncSession, username: str, full_name: str, role: Role, password_hash: str
) -> User:
    user = await db.scalar(
        select(User)
        .options(selectinload(User.roles))
        .where(User.username == username)
    )
    if user is None:
        first_name, _, last_name = full_name.partition(" ")
        user = User(
            username=username,
            email=f"{username}@quick-login.local",
            full_name=full_name,
            first_name=first_name or None,
            last_name=last_name or None,
            hashed_password=password_hash,
            is_active=True,
            is_superuser=False,
        )
        user.roles = [role]
        db.add(user)
        await db.flush()
    else:
        user.hashed_password = password_hash
        if all(r.id != role.id for r in user.roles):
            user.roles.append(role)
    return user


async def main() -> None:
    load_modules()
    password = _quick_login_password()
    password_hash = hash_password(password)

    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as db:
        roles = {
            role.code: role
            for role in (await db.scalars(select(Role))).all()
        }
        for username, full_name, role_code in PERSONAS:
            role = roles.get(role_code.value)
            if role is None:
                raise SystemExit(f"Role {role_code} is missing; run the role seeds first")
            await _ensure_user(db, username, full_name, role, password_hash)
            print(f"persona ready: {username} ({role_code.value})")

        # The Administrator quick-login button signs in as `admin`.
        admin = await db.scalar(select(User).where(User.username == "admin"))
        if admin is None:
            raise SystemExit("No `admin` user found; create it first")
        admin.hashed_password = password_hash
        admin.is_active = True
        print("admin password set to the quick-login password")

        await db.commit()
    await engine.dispose()
    print("done")


if __name__ == "__main__":
    asyncio.run(main())
