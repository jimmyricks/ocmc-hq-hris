"""Allow HR to record replacement punch times as DTR adjustments."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261205_dtr_punch_overrides"
down_revision: Union[str, None] = "20261203_payroll_core"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("dtr_adjustments", sa.Column("punch_in_override", sa.DateTime(timezone=True), nullable=True))
    op.add_column("dtr_adjustments", sa.Column("punch_out_override", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("dtr_adjustments", "punch_out_override")
    op.drop_column("dtr_adjustments", "punch_in_override")
