"""Persist payroll line-rate adjustment reasons."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261202_payroll_adj_reason"
down_revision: Union[str, None] = "20261127_assistant_conversations"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "payroll_line_item",
        sa.Column("adjustment_reason", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("payroll_line_item", "adjustment_reason")
