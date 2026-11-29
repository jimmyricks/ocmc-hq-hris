"""Merge the attendance and inventory migration branches."""

from typing import Sequence, Union


revision: str = "20261108_merge_inv_attendance"
down_revision: Union[str, Sequence[str], None] = (
    "20261107_attendance_records",
    "20261107_inventory",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
