"""Add avatar_path and nickname to core_users.

Revision ID: a7b3c9d2e1f4
Revises: f6c3a9d2e184
Create Date: 2026-12-15
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a7b3c9d2e1f4"
down_revision: Union[str, None] = "f6c3a9d2e184"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("core_users", sa.Column("avatar_path", sa.String(length=500), nullable=True))
    op.add_column("core_users", sa.Column("nickname", sa.String(length=100), nullable=True))


def downgrade() -> None:
    op.drop_column("core_users", "nickname")
    op.drop_column("core_users", "avatar_path")
