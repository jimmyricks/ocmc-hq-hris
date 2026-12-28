"""Add parent_task_id self-reference to task for album stage subtasks.

A subtask is a task row whose parent_task_id points at the song task. It is
nullable; existing tasks stay top-level. Album / EP projects only — enforced
in the service layer, not the schema.

Revision ID: e7f1a3b5c9d2
Revises: b9d4e2a7c1f3
Create Date: 2026-12-28
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e7f1a3b5c9d2"
down_revision: Union[str, None] = "b9d4e2a7c1f3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "task",
        sa.Column("parent_task_id", sa.String(50), nullable=True),
    )
    op.create_foreign_key(
        "fk_task_parent_task",
        "task",
        "task",
        ["parent_task_id"],
        ["id"],
    )
    op.create_index("ix_task_parent_task_id", "task", ["parent_task_id"])


def downgrade() -> None:
    op.drop_index("ix_task_parent_task_id", table_name="task")
    op.drop_constraint("fk_task_parent_task", "task", type_="foreignkey")
    op.drop_column("task", "parent_task_id")
