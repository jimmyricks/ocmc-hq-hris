"""Add project-type scope to task types.

Null keeps a task type shared across every project type. The canonical album
stage types are scoped to Album / EP catalogs.

Revision ID: f7c2a1b3d4e5
Revises: e7f1a3b5c9d2
Create Date: 2026-12-29
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f7c2a1b3d4e5"
down_revision: Union[str, None] = "e7f1a3b5c9d2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("task_type", sa.Column("project_type", sa.String(30), nullable=True))
    op.create_check_constraint(
        "ck_task_type_project_type",
        "task_type",
        "project_type IS NULL OR project_type IN ('album_ep', 'event', 'general')",
    )
    op.execute(
        sa.text(
            """
            UPDATE task_type
            SET project_type = 'album_ep'
            WHERE lower(name) IN ('writing', 'arrangement', 'recording', 'mixing and mastering')
              AND project_type IS NULL
            """
        )
    )


def downgrade() -> None:
    op.drop_constraint("ck_task_type_project_type", "task_type", type_="check")
    op.drop_column("task_type", "project_type")
