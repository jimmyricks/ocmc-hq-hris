"""Registration invitations and email verifications

Revision ID: c8f1a2b3d4e5
Revises: b7d2f4a9c1e6
Create Date: 2026-12-11
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c8f1a2b3d4e5"
down_revision: Union[str, None] = "b7d2f4a9c1e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "core_registration_invites",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("consumed_at", sa.DateTime(), nullable=True),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["created_by"], ["core_users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash", name="uq_core_registration_invites_token_hash"),
    )
    op.create_index("ix_core_registration_invites_email", "core_registration_invites", ["email"])
    op.create_index("ix_core_registration_invites_created_by", "core_registration_invites", ["created_by"])

    op.create_table(
        "core_registration_verifications",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("invite_id", sa.String(length=36), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=True),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("consumed_at", sa.DateTime(), nullable=True),
        sa.Column("last_sent_at", sa.DateTime(), nullable=True),
        sa.Column("send_count", sa.Integer(), server_default="0", nullable=False),
        sa.ForeignKeyConstraint(["invite_id"], ["core_registration_invites.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("invite_id", name="uq_core_registration_verifications_invite_id"),
        sa.UniqueConstraint("token_hash", name="uq_core_registration_verifications_token_hash"),
    )
    op.create_index("ix_core_registration_verifications_email", "core_registration_verifications", ["email"])
    op.create_index("ix_core_registration_verifications_username", "core_registration_verifications", ["username"])

    bind = op.get_bind()
    for column in ("email", "username"):
        duplicate = bind.execute(
            sa.text(
                f"SELECT lower({column}) FROM core_users "
                f"GROUP BY lower({column}) HAVING count(*) > 1 LIMIT 1"
            )
        ).first()
        if duplicate:
            raise RuntimeError(
                f"Cannot create uq_core_users_lower_{column}: duplicate case-insensitive {column} value {duplicate[0]!r}"
            )

    op.execute("CREATE UNIQUE INDEX uq_core_users_lower_email ON core_users (lower(email))")
    op.execute("CREATE UNIQUE INDEX uq_core_users_lower_username ON core_users (lower(username))")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_core_users_lower_username")
    op.execute("DROP INDEX IF EXISTS uq_core_users_lower_email")
    op.drop_index("ix_core_registration_verifications_username", table_name="core_registration_verifications")
    op.drop_index("ix_core_registration_verifications_email", table_name="core_registration_verifications")
    op.drop_table("core_registration_verifications")
    op.drop_index("ix_core_registration_invites_created_by", table_name="core_registration_invites")
    op.drop_index("ix_core_registration_invites_email", table_name="core_registration_invites")
    op.drop_table("core_registration_invites")
