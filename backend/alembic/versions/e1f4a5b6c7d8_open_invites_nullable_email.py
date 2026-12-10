"""Open invites: invitation email becomes optional

Revision ID: e1f4a5b6c7d8
Revises: d9e2f3a4b5c6
Create Date: 2026-12-11
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "e1f4a5b6c7d8"
down_revision: Union[str, None] = "d9e2f3a4b5c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("core_registration_invites", "email", existing_type=sa.String(length=255), nullable=True)


def downgrade() -> None:
    bind = op.get_bind()
    dangling = bind.execute(
        sa.text("SELECT 1 FROM core_registration_invites WHERE email IS NULL LIMIT 1")
    ).first()
    if dangling:
        raise RuntimeError("Cannot downgrade: open invitations without an email exist")
    op.alter_column("core_registration_invites", "email", existing_type=sa.String(length=255), nullable=False)
