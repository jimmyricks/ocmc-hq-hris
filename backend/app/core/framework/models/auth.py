"""
Core Framework Authentication Models
==================================
User, Role, and EntityPermission models for the Core Framework.
These are system entities that require DEVELOPER_MODE to edit.
"""
import uuid
from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    Index,
    String,
    func,
    Boolean,
    DateTime,
    ForeignKey,
    Numeric,
    Integer,
    Table,
    Column,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.core.roles import role_code_from_name


# Association table for User-Role many-to-many relationship
user_roles = Table(
    "core_user_roles",  # Renamed with core_ prefix
    Base.metadata,
    Column("user_id", String(36), ForeignKey("core_users.id"), primary_key=True),
    Column("role_id", String(36), ForeignKey("core_roles.id"), primary_key=True),
)


class User(Base):
    """Core Framework User model - System entity requiring DEVELOPER_MODE to edit."""
    __tablename__ = "core_users"
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str] = mapped_column(String(100), nullable=True)
    contact_number: Mapped[str] = mapped_column(String(50), nullable=True)
    nickname: Mapped[str] = mapped_column(String(100), nullable=True)
    avatar_path: Mapped[str] = mapped_column(String(500), nullable=True)
    department: Mapped[str] = mapped_column(String(100), nullable=True)
    site: Mapped[str] = mapped_column(String(100), nullable=True)
    employee_id: Mapped[str] = mapped_column(String(36), nullable=True)
    is_monthly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    is_task_based: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    base_rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    rate_divisor: Mapped[int] = mapped_column(
        Integer, nullable=False, default=313, server_default="313"
    )
    hours_per_day: Mapped[Decimal] = mapped_column(
        Numeric(4, 2), nullable=False, default=8, server_default="8"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    failed_login_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    roles: Mapped[list["Role"]] = relationship(
        "Role",
        secondary=user_roles,
        back_populates="users",
    )

    __table_args__ = (
        Index("uq_core_users_lower_email", func.lower(email), unique=True),
        Index("uq_core_users_lower_username", func.lower(username), unique=True),
    )


class Role(Base):
    """Core Framework Role model - System entity requiring DEVELOPER_MODE to edit."""
    __tablename__ = "core_roles"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        default=lambda ctx: role_code_from_name(ctx.get_current_parameters()["name"]),
    )
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    users: Mapped[list["User"]] = relationship(
        "User",
        secondary=user_roles,
        back_populates="roles",
    )
    permissions: Mapped[list["EntityPermission"]] = relationship(
        "EntityPermission",
        back_populates="role",
        cascade="all, delete-orphan",
    )


class EntityPermission(Base):
    """Core Framework EntityPermission model - System entity requiring DEVELOPER_MODE to edit."""
    __tablename__ = "core_entity_permissions"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    role_id: Mapped[str] = mapped_column(String(36), ForeignKey("core_roles.id"), nullable=True)  # TEMP: required disabled
    entity_name: Mapped[str] = mapped_column(String(100), nullable=True)  # TEMP: required disabled
    can_read: Mapped[bool] = mapped_column(Boolean, default=False)
    can_create: Mapped[bool] = mapped_column(Boolean, default=False)
    can_update: Mapped[bool] = mapped_column(Boolean, default=False)
    can_delete: Mapped[bool] = mapped_column(Boolean, default=False)
    can_select: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    can_export: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    can_import: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    in_sidebar: Mapped[bool] = mapped_column(Boolean, default=False)
    row_scope: Mapped[str] = mapped_column(
        String(20), nullable=False, default="all", server_default="all"
    )

    role: Mapped["Role"] = relationship("Role", back_populates="permissions")


class UserSession(Base):
    """Active user session — created on login, revoked on logout or by admin."""
    __tablename__ = "core_user_sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("core_users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    refresh_jti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str] = mapped_column(String(500), nullable=True)
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    revoked_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)


class APIKey(Base):
    """Integration API key — issued by admin, used in Bearer auth as an alternative to JWT."""
    __tablename__ = "core_api_keys"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("core_users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    # Store only a secure hash; the raw key is shown once on creation
    key_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(12), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[str] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    last_used_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)


class RegistrationInvite(Base):
    """Invitation capability for invite-only account registration."""
    __tablename__ = "core_registration_invites"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("core_users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class RegistrationVerification(Base):
    """Pending registration details and one-time email verification capability."""
    __tablename__ = "core_registration_verifications"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    invite_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("core_registration_invites.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    send_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


__all__ = [
    "User",
    "Role",
    "EntityPermission",
    "user_roles",
    "UserSession",
    "APIKey",
    "RegistrationInvite",
    "RegistrationVerification",
]
