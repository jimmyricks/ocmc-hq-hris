"""Allow company-wide attendance records without a workspace association."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261109_company_attendance"
down_revision: Union[str, None] = "20261108_merge_inv_attendance"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("attendance_record"):
        return

    columns = {
        column["name"]: column for column in inspector.get_columns("attendance_record")
    }
    workspace_column = columns.get("workspace_id")
    if workspace_column and not workspace_column["nullable"]:
        with op.batch_alter_table("attendance_record") as batch:
            batch.alter_column(
                "workspace_id",
                existing_type=sa.String(length=50),
                nullable=True,
            )

    indexes = {
        index["name"] for index in sa.inspect(bind).get_indexes("attendance_record")
    }
    if "uq_attendance_company_user_date_kind" not in indexes:
        op.create_index(
            "uq_attendance_company_user_date_kind",
            "attendance_record",
            ["user_id", "work_date", "kind"],
            unique=True,
            postgresql_where=sa.text("workspace_id IS NULL"),
            sqlite_where=sa.text("workspace_id IS NULL"),
        )


def downgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("attendance_record"):
        return
    indexes = {
        index["name"] for index in sa.inspect(bind).get_indexes("attendance_record")
    }
    if "uq_attendance_company_user_date_kind" in indexes:
        op.drop_index(
            "uq_attendance_company_user_date_kind",
            table_name="attendance_record",
        )
