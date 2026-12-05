"""Add an explicit assigned flag to employee task-type rows.

Revision ID: 20261212_task_assignment_flag
Revises: 20261211_eligibility_cutover

A row's rate can be set before the employee is assigned. Assignment requires
is_assigned = true.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261212_task_assignment_flag"
down_revision: Union[str, None] = "20261211_eligibility_cutover"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_task_rate",
        sa.Column("is_assigned", sa.Boolean(), nullable=False, server_default=sa.true()),
    )


def downgrade() -> None:
    op.drop_column("user_task_rate", "is_assigned")
