"""Allow employee task rates to inherit the task-type base rate.

A null user_task_rate.rate now means the employee is eligible for the task type
but uses task_type.default_rate. A non-null value is an employee-specific
override. Downgrading cannot represent inherited rates, so null rates are first
copied from the type default; rows that still have no representable rate are
removed before the column becomes non-nullable again.

Revision ID: d5f7a9c2e4b8
Revises: a4f6c2e9d31b
Create Date: 2026-12-29
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d5f7a9c2e4b8"
down_revision: Union[str, None] = "a4f6c2e9d31b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "user_task_rate",
        "rate",
        existing_type=sa.Numeric(12, 2),
        nullable=True,
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE user_task_rate utr
        SET rate = tt.default_rate
        FROM task_type tt
        WHERE tt.id = utr.task_type_id
          AND utr.rate IS NULL
          AND tt.default_rate IS NOT NULL
        """
    )
    op.execute("DELETE FROM user_task_rate WHERE rate IS NULL")
    op.alter_column(
        "user_task_rate",
        "rate",
        existing_type=sa.Numeric(12, 2),
        nullable=False,
    )
