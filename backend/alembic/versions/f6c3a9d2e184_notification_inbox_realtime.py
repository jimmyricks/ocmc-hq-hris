"""Add inbox indexes and notification deduplication.

Revision ID: f6c3a9d2e184
Revises: c4d7e9f1a2b3
Create Date: 2026-12-15
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f6c3a9d2e184"
down_revision: Union[str, None] = "c4d7e9f1a2b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("notification", sa.Column("dedupe_key", sa.String(length=255), nullable=True))
    op.create_unique_constraint("uq_notification_dedupe_key", "notification", ["dedupe_key"])
    op.create_index(
        "ix_notification_user_created_id",
        "notification",
        ["user_id", "created_at", "id"],
    )
    op.create_index(
        "ix_notification_user_read_created",
        "notification",
        ["user_id", "is_read", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_notification_user_read_created", table_name="notification")
    op.drop_index("ix_notification_user_created_id", table_name="notification")
    op.drop_constraint("uq_notification_dedupe_key", "notification", type_="unique")
    op.drop_column("notification", "dedupe_key")
