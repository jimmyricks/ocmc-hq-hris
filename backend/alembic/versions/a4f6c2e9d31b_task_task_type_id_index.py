"""Index task_type_id for project-task type filtering.

Revision ID: a4f6c2e9d31b
Revises: f7c2a1b3d4e5
Create Date: 2026-12-29
"""

from alembic import op

revision = "a4f6c2e9d31b"
down_revision = "f7c2a1b3d4e5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_task_task_type_id", "task", ["task_type_id"])


def downgrade() -> None:
    op.drop_index("ix_task_task_type_id", table_name="task")
