"""
Core Layer: Authentication & Security

Password hashing (Argon2id; legacy bcrypt hashes are accepted and upgraded on
login), typed JWT access and refresh tokens bound to a server-side session,
refresh rotation with reuse detection, and the current-user dependencies.

Clean Architecture Layer: Core
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional
import unicodedata
from uuid import uuid4

import jwt
from fastapi import Depends, Header, HTTPException, status
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.framework.models.auth import User, UserSession
from app.core.permissions import is_superuser_role

ALGORITHM = "HS256"
ISSUER = "oc-hq"
AUDIENCE = "oc-hq-api"
TokenType = Literal["access", "refresh"]
_REQUIRED_CLAIMS = ["sub", "sid", "typ", "jti", "iat", "nbf", "exp", "iss", "aud"]
_password_hasher = PasswordHash((Argon2Hasher(), BcryptHasher()))


def _nfc(password: str) -> str:
    return unicodedata.normalize("NFC", password)


def hash_password(password: str) -> str:
    return _password_hasher.hash(_nfc(password))


def verify_password(password: str, hashed: str) -> tuple[bool, Optional[str]]:
    """Return (is_valid, upgraded_hash), accepting legacy unnormalized hashes."""
    is_valid, upgraded_hash = _password_hasher.verify_and_update(password, hashed)
    if is_valid:
        return is_valid, upgraded_hash
    normalized = _nfc(password)
    if normalized != password:
        return _password_hasher.verify_and_update(normalized, hashed)
    return False, None


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


@dataclass
class CurrentUser:
    id: str
    username: str
    roles: list[str]
    role_ids: list[str] = field(default_factory=list)
    employee_id: Optional[str] = None
    is_superuser: bool = False
    session_id: Optional[str] = None


ANONYMOUS_USER = CurrentUser(id="anonymous", username="anonymous", roles=[], role_ids=[])


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    session_id: str


def _encode(*, user_id: str, session_id: str, token_type: TokenType, jti: str, lifetime: timedelta) -> str:
    issued_at = datetime.now(timezone.utc)
    claims = {
        "sub": user_id,
        "sid": session_id,
        "typ": token_type,
        "jti": jti,
        "iat": issued_at,
        "nbf": issued_at,
        "exp": issued_at + lifetime,
        "iss": ISSUER,
        "aud": AUDIENCE,
    }
    return jwt.encode(claims, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str, token_type: TokenType) -> dict:
    claims = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[ALGORITHM],
        audience=AUDIENCE,
        issuer=ISSUER,
        options={"require": _REQUIRED_CLAIMS},
    )
    if claims["typ"] != token_type:
        raise jwt.InvalidTokenError("Wrong token type")
    return claims


def _issue_pair(user_id: str, session_id: str, refresh_jti: str) -> TokenPair:
    return TokenPair(
        access_token=_encode(
            user_id=user_id,
            session_id=session_id,
            token_type="access",
            jti=uuid4().hex,
            lifetime=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        ),
        refresh_token=_encode(
            user_id=user_id,
            session_id=session_id,
            token_type="refresh",
            jti=refresh_jti,
            lifetime=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        ),
        session_id=session_id,
    )


async def open_session(
    db: AsyncSession,
    user: User,
    *,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> TokenPair:
    session = UserSession(
        id=str(uuid4()),
        user_id=user.id,
        refresh_jti=uuid4().hex,
        ip_address=ip_address,
        user_agent=user_agent[:500] if user_agent else None,
        expires_at=_now() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(session)
    await db.flush()
    return _issue_pair(user.id, session.id, session.refresh_jti)


async def rotate_session(db: AsyncSession, refresh_token: str) -> tuple[User, TokenPair]:
    """Exchange a refresh token for a new pair. Reuse of an old refresh token revokes the session."""
    try:
        claims = decode_token(refresh_token, "refresh")
    except jwt.PyJWTError:
        raise _unauthorized("Invalid refresh token")

    session = await db.scalar(
        select(UserSession).where(UserSession.id == claims["sid"]).with_for_update()
    )
    if session is None or session.user_id != claims["sub"] or session.is_revoked or session.expires_at <= _now():
        raise _unauthorized("Invalid refresh token")

    if session.refresh_jti != claims["jti"]:
        session.is_revoked = True
        session.revoked_at = _now()
        await db.commit()
        raise _unauthorized("Refresh token reuse detected; session revoked")

    user = await _active_user(db, session.user_id)
    if user is None:
        raise _unauthorized("Invalid refresh token")

    session.refresh_jti = uuid4().hex
    await db.flush()
    return user, _issue_pair(user.id, session.id, session.refresh_jti)


async def revoke_session_by_token(db: AsyncSession, refresh_token: str) -> None:
    try:
        claims = decode_token(refresh_token, "refresh")
    except jwt.PyJWTError:
        return
    await db.execute(
        update(UserSession)
        .where(UserSession.id == claims["sid"], UserSession.user_id == claims["sub"])
        .values(is_revoked=True, revoked_at=_now())
    )


async def revoke_user_sessions(db: AsyncSession, user_id: str) -> None:
    await db.execute(
        update(UserSession)
        .where(UserSession.user_id == user_id, UserSession.is_revoked.is_(False))
        .values(is_revoked=True, revoked_at=_now())
    )


async def _active_user(db: AsyncSession, user_id: str) -> Optional[User]:
    return await db.scalar(
        select(User)
        .where(User.id == user_id, User.is_active.is_(True))
        .options(selectinload(User.roles))
    )


def build_current_user(user: User, session_id: Optional[str] = None) -> CurrentUser:
    role_codes = [role.code for role in user.roles]
    return CurrentUser(
        id=user.id,
        username=user.username,
        roles=role_codes,
        role_ids=[role.id for role in user.roles],
        employee_id=user.employee_id,
        is_superuser=is_superuser_role(role_codes, user.is_superuser),
        session_id=session_id,
    )


async def get_current_user_from_token(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    if not authorization or not authorization.startswith("Bearer "):
        return ANONYMOUS_USER
    try:
        claims = decode_token(authorization.removeprefix("Bearer ").strip(), "access")
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Token expired")
    except jwt.PyJWTError:
        raise _unauthorized("Invalid token")

    session = await db.scalar(
        select(UserSession).where(UserSession.id == claims["sid"], UserSession.user_id == claims["sub"])
    )
    if session is None or session.is_revoked or session.expires_at <= _now():
        raise _unauthorized("Invalid token")

    user = await _active_user(db, claims["sub"])
    if user is None:
        raise _unauthorized("Invalid token")
    return build_current_user(user, session.id)


async def require_authenticated_user(
    current_user: CurrentUser = Depends(get_current_user_from_token),
) -> CurrentUser:
    if current_user.id == ANONYMOUS_USER.id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return current_user


def is_system_admin_user(current_user: CurrentUser) -> bool:
    return is_superuser_role(current_user.roles, current_user.is_superuser)


async def require_system_admin_user(
    current_user: CurrentUser = Depends(require_authenticated_user),
) -> CurrentUser:
    if not is_system_admin_user(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="System administrator access required",
        )
    return current_user
