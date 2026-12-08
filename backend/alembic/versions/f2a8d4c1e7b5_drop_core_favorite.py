"""Drop the core_favorite table.

The favorites feature (pinned records) is removed. It had no UI caller. The
table was empty in every environment (checked before this revision). The
downgrade recreates it with the same DDL as the baseline.

Revision ID: f2a8d4c1e7b5
Revises: e5b9c3a8d1f0
Create Date: 2026-12-08
"""

import sqlalchemy as sa
from alembic import op

revision = "f2a8d4c1e7b5"
down_revision = "e5b9c3a8d1f0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index("ix_core_favorite_user_id", table_name="core_favorite")
    op.drop_index("ix_core_favorite_record_id", table_name="core_favorite")
    op.drop_index("ix_core_favorite_entity_name", table_name="core_favorite")
    op.drop_table("core_favorite")


def downgrade() -> None:
    op.create_table(
        "core_favorite",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("entity_name", sa.String(length=100), nullable=False),
        sa.Column("record_id", sa.String(length=100), nullable=False),
        sa.Column("label", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["core_users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "entity_name", "record_id", name="uq_core_favorite_user_entity_record"),
    )
    op.create_index("ix_core_favorite_entity_name", "core_favorite", ["entity_name"], unique=False)
    op.create_index("ix_core_favorite_record_id", "core_favorite", ["record_id"], unique=False)
    op.create_index("ix_core_favorite_user_id", "core_favorite", ["user_id"], unique=False)
