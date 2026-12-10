"""Reset task statuses for the canonical workflow.

Revision ID: a1f3c9e7b5d2
Revises: f2a8d4c1e7b5
Create Date: 2026-12-09

The task lifecycle changed to To Do -> In Progress -> For Review -> Approved
-> Closed. Existing non-payroll-locked tasks reset to ``to_do`` regardless of
their previous state; payroll-locked tasks are immutable and keep their
``approved`` status, which remains a canonical state.
"""

from alembic import op

revision = "a1f3c9e7b5d2"
down_revision = "f2a8d4c1e7b5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE task
        SET status = 'to_do'
        WHERE payroll_period_id IS NULL
          AND status != 'to_do'
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE task
        SET status = CASE status
            WHEN 'to_do' THEN 'draft'
            WHEN 'in_progress' THEN 'pending'
            WHEN 'for_review' THEN 'for_approval'
            ELSE status
        END
        WHERE payroll_period_id IS NULL
        """
    )
