"""Drop the core_attachment table.

The generic attachment feature (entity attachment routes, system attachment
routes, and timeline attachment events) is removed. The table was empty in
every environment (checked before this revision). The downgrade recreates it
with the same DDL as the baseline.

Revision ID: e5b9c3a8d1f0
Revises: d4e8a1f7b2c9
Create Date: 2026-12-08
"""

import sqlalchemy as sa
from alembic import op

revision = "e5b9c3a8d1f0"
down_revision = "d4e8a1f7b2c9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index("ix_core_attachment_record_id", table_name="core_attachment")
    op.drop_index("ix_core_attachment_entity_name", table_name="core_attachment")
    op.drop_table("core_attachment")


def downgrade() -> None:
    op.create_table(
        "core_attachment",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("entity_name", sa.String(length=100), nullable=False),
        sa.Column("record_id", sa.String(length=100), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("original_name", sa.String(length=255), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=True),
        sa.Column("uploaded_by", sa.String(length=100), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_core_attachment_entity_name", "core_attachment", ["entity_name"], unique=False)
    op.create_index("ix_core_attachment_record_id", "core_attachment", ["record_id"], unique=False)
