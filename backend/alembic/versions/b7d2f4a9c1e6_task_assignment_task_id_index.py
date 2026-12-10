"""Index task assignment lookups by task.

Revision ID: b7d2f4a9c1e6
Revises: a1f3c9e7b5d2
Create Date: 2026-12-10
"""

from alembic import op

revision = "b7d2f4a9c1e6"
down_revision = "a1f3c9e7b5d2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_task_assignment_task_id", "task_assignment", ["task_id"])


def downgrade() -> None:
    op.drop_index("ix_task_assignment_task_id", table_name="task_assignment")
