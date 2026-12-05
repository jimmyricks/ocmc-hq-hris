"""Rewrite stored payslip snapshots from employment_type to pay-type flags.

Revision ID: 20261210_payslip_pay_type_labels
Revises: 20261209_employee_pay_types

Payslip snapshots are immutable (trigger payslips_immutable). The trigger is
disabled only for this data rewrite and re-enabled in the same transaction.
"""
from typing import Sequence, Union

from alembic import op


revision: str = "20261210_payslip_pay_type_labels"
down_revision: Union[str, None] = "20261209_employee_pay_types"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE payslips DISABLE TRIGGER payslips_immutable")
    op.execute(
        """
        UPDATE payslips
        SET snapshot = (snapshot - 'employment_type') || jsonb_build_object(
            'is_monthly', snapshot->>'employment_type' = 'full_time',
            'is_task_based', snapshot->>'employment_type' = 'part_time'
        )
        WHERE snapshot ? 'employment_type'
        """
    )
    op.execute("ALTER TABLE payslips ENABLE TRIGGER payslips_immutable")


def downgrade() -> None:
    op.execute("ALTER TABLE payslips DISABLE TRIGGER payslips_immutable")
    op.execute(
        """
        UPDATE payslips
        SET snapshot = (snapshot - 'is_monthly' - 'is_task_based') || jsonb_build_object(
            'employment_type',
            CASE WHEN (snapshot->>'is_monthly')::boolean THEN 'full_time' ELSE 'part_time' END
        )
        WHERE snapshot ? 'is_monthly'
        """
    )
    op.execute("ALTER TABLE payslips ENABLE TRIGGER payslips_immutable")
