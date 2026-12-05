"""Replace employee employment_type with independent monthly and task-based flags.

Revision ID: 20261209_employee_pay_types
Revises: 20261208_global_task_types

full_time maps to is_monthly and part_time maps to is_task_based. The
downgrade is lossy for employees who are both: they return to full_time.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261209_employee_pay_types"
down_revision: Union[str, None] = "20261208_global_task_types"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("core_users", sa.Column("is_monthly", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("core_users", sa.Column("is_task_based", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.execute(
        "UPDATE core_users SET is_monthly = (employment_type = 'full_time'), "
        "is_task_based = (employment_type = 'part_time')"
    )
    with op.batch_alter_table("core_users") as batch:
        batch.drop_constraint("ck_core_users_employment_type", type_="check")
        batch.drop_column("employment_type")

    op.add_column("payroll_runs", sa.Column("is_monthly", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("payroll_runs", sa.Column("is_task_based", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.execute(
        "UPDATE payroll_runs SET is_monthly = (employment_type = 'full_time'), "
        "is_task_based = (employment_type = 'part_time')"
    )
    op.drop_column("payroll_runs", "employment_type")


def downgrade() -> None:
    op.add_column("payroll_runs", sa.Column("employment_type", sa.String(length=20), nullable=True))
    op.execute(
        "UPDATE payroll_runs SET employment_type = CASE WHEN is_monthly THEN 'full_time' ELSE 'part_time' END"
    )
    with op.batch_alter_table("payroll_runs") as batch:
        batch.alter_column("employment_type", existing_type=sa.String(length=20), nullable=False)
        batch.drop_column("is_task_based")
        batch.drop_column("is_monthly")

    op.add_column("core_users", sa.Column("employment_type", sa.String(length=20), nullable=True))
    op.execute(
        "UPDATE core_users SET employment_type = CASE WHEN is_monthly THEN 'full_time' ELSE 'part_time' END"
    )
    with op.batch_alter_table("core_users") as batch:
        batch.alter_column(
            "employment_type",
            existing_type=sa.String(length=20),
            nullable=False,
            server_default="part_time",
        )
        batch.create_check_constraint(
            "ck_core_users_employment_type",
            "employment_type IN ('full_time','part_time')",
        )
        batch.drop_column("is_task_based")
        batch.drop_column("is_monthly")
