"""Drop the unused out-of-scope flag from tasks.

Revision ID: 20261213_drop_out_of_scope
Revises: 20261212_task_assignment_flag

Payroll now lists every approved task, so the flag no longer affects pay.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261213_drop_out_of_scope"
down_revision: Union[str, None] = "20261212_task_assignment_flag"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("task", "is_out_of_scope")


def downgrade() -> None:
    op.add_column("task", sa.Column("is_out_of_scope", sa.Boolean(), nullable=False, server_default=sa.false()))
