"""Add employee attendance records for regular and overtime sessions."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261107_attendance_records"
down_revision: Union[str, None] = "20261106_bahandi_integration"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table("attendance_record"):
        op.create_table(
            "attendance_record",
            sa.Column("user_id", sa.String(50), nullable=False),
            sa.Column("workspace_id", sa.String(50), nullable=False),
            sa.Column("work_date", sa.Date(), nullable=False),
            sa.Column("kind", sa.String(20), nullable=False),
            sa.Column("status", sa.String(20), nullable=False, server_default="open"),
            sa.Column("started_at", sa.DateTime(), nullable=False),
            sa.Column("ended_at", sa.DateTime(), nullable=True),
            sa.Column("credited_hours", sa.Numeric(10, 6), nullable=True),
            sa.Column("reviewed_by", sa.String(50), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(), nullable=True),
            sa.Column("review_note", sa.String(1000), nullable=True),
            sa.Column("id", sa.String(50), nullable=False),
            sa.Column("created_by", sa.String(50), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("last_modified_by", sa.String(50), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["core_users.id"]),
            sa.ForeignKeyConstraint(["workspace_id"], ["workspace.id"]),
            sa.ForeignKeyConstraint(["reviewed_by"], ["core_users.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "user_id", "workspace_id", "work_date", "kind",
                name="uq_attendance_user_workspace_date_kind",
            ),
            sa.CheckConstraint("kind IN ('regular', 'overtime')", name="ck_attendance_kind"),
            sa.CheckConstraint(
                "status IN ('open', 'pending', 'approved', 'rejected')",
                name="ck_attendance_status",
            ),
        )
        op.create_index("ix_attendance_record_user_id", "attendance_record", ["user_id"])
        op.create_index(
            "ix_attendance_record_workspace_id", "attendance_record", ["workspace_id"]
        )
        op.create_index("ix_attendance_record_work_date", "attendance_record", ["work_date"])
        op.create_index(
            "uq_attendance_one_open_session_per_user",
            "attendance_record",
            ["user_id"],
            unique=True,
            postgresql_where=sa.text("status = 'open'"),
            sqlite_where=sa.text("status = 'open'"),
        )


def downgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("attendance_record"):
        op.drop_table("attendance_record")
