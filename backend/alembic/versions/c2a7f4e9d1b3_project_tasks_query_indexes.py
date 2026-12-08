"""Indexes for the project task list: project, status, due date, and assignee.

Revision ID: c2a7f4e9d1b3
Revises: b3e9a1c7d2f4
Create Date: 2026-12-08
"""

from alembic import op

revision = "c2a7f4e9d1b3"
down_revision = "b3e9a1c7d2f4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_task_project_id", "task", ["project_id"])
    op.create_index("ix_task_status", "task", ["status"])
    op.create_index("ix_task_due_date", "task", ["due_date"])
    op.create_index("ix_task_assignment_user_id", "task_assignment", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_task_assignment_user_id", table_name="task_assignment")
    op.drop_index("ix_task_due_date", table_name="task")
    op.drop_index("ix_task_status", table_name="task")
    op.drop_index("ix_task_project_id", table_name="task")
