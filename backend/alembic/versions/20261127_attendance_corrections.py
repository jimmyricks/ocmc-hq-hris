"""Add employee attendance correction requests for HR review."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261127_attendance_corrections"
down_revision: Union[str, None] = "20261127_audit_immutability"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "attendance_correction_request",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("created_by", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("last_modified_by", sa.String(50), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column(
            "attendance_record_id",
            sa.String(50),
            sa.ForeignKey("attendance_record.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "user_id", sa.String(50), sa.ForeignKey("core_users.id"), nullable=False
        ),
        sa.Column("proposed_started_at", sa.DateTime(), nullable=False),
        sa.Column("proposed_ended_at", sa.DateTime(), nullable=False),
        sa.Column("reason", sa.String(1000), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("reviewed_by", sa.String(50), sa.ForeignKey("core_users.id")),
        sa.Column("reviewed_at", sa.DateTime()),
        sa.Column("review_note", sa.String(1000)),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_attendance_correction_status",
        ),
    )
    op.create_index(
        "ix_attendance_correction_request_user_id",
        "attendance_correction_request",
        ["user_id"],
    )
    op.create_index(
        "uq_attendance_correction_one_pending_per_record",
        "attendance_correction_request",
        ["attendance_record_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
        sqlite_where=sa.text("status = 'pending'"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_attendance_correction_one_pending_per_record",
        table_name="attendance_correction_request",
    )
    op.drop_index(
        "ix_attendance_correction_request_user_id",
        table_name="attendance_correction_request",
    )
    op.drop_table("attendance_correction_request")
