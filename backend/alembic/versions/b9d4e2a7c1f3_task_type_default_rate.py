"""Add default_rate to task_type.

The default is pre-filled when HR adds a task type to an employee. Existing
employee rates and approved snapshots are not changed.

Revision ID: b9d4e2a7c1f3
Revises: a7b3c9d2e1f4
Create Date: 2026-12-26
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b9d4e2a7c1f3"
down_revision: Union[str, None] = "a7b3c9d2e1f4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("task_type", sa.Column("default_rate", sa.Numeric(12, 2), nullable=True))


def downgrade() -> None:
    op.drop_column("task_type", "default_rate")
