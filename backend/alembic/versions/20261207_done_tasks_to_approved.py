"""Treat approved-but-unpaid done tasks as approved; the done state is removed."""

from typing import Sequence, Union

from alembic import op


revision: str = "20261207_done_tasks_to_approved"
down_revision: Union[str, None] = "20261206_task_closed_on_payslip"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "UPDATE task SET status = 'approved' "
        "WHERE status = 'done' AND approved_at IS NOT NULL AND payroll_period_id IS NULL"
    )


def downgrade() -> None:
    pass
