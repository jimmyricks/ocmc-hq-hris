"""Drop task-type rollback snapshots and clear employee task setup.

Revision ID: 20261211_eligibility_cutover
Revises: 20261210_payslip_pay_type_labels

An employee's task-type list is their user_task_rate rows. Existing rows are
cleared so every employee starts with no task types. Approved payslips keep
their stored amounts. The rollback snapshot tables from 20261208 are dropped,
so that migration can no longer be downgraded. Restore from a backup instead.
"""
from typing import Sequence, Union

from alembic import op


revision: str = "20261211_eligibility_cutover"
down_revision: Union[str, None] = "20261210_payslip_pay_type_labels"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("DELETE FROM user_task_rate")
    op.execute("DROP TABLE task_type_id_map")
    op.execute("DROP TABLE user_task_rate_pre_global")
    op.execute("DROP TABLE task_type_pre_global")


def downgrade() -> None:
    raise NotImplementedError(
        "Rollback snapshots were dropped and rates were cleared. Restore from a backup."
    )
