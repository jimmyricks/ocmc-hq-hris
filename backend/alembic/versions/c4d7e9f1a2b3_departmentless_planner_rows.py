"""Allow planner rows to belong to no department.

Revision ID: c4d7e9f1a2b3
Revises: b8f4a2c6d1e9
Create Date: 2026-12-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c4d7e9f1a2b3"
down_revision: Union[str, None] = "b8f4a2c6d1e9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLES = (
    "planner_event",
    "schedule_series",
    "workspace_resource",
    "resource_booking",
)


def upgrade() -> None:
    for table in TABLES:
        op.alter_column(
            table,
            "workspace_id",
            existing_type=sa.String(length=50),
            nullable=True,
        )


def downgrade() -> None:
    for table in reversed(TABLES):
        op.alter_column(
            table,
            "workspace_id",
            existing_type=sa.String(length=50),
            nullable=False,
        )
