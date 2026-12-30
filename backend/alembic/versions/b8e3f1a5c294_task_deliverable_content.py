"""Add task.deliverable_content for pre-submission text deliverables.

Revision ID: b8e3f1a5c294
Revises: a4f6c2e9d31b
Create Date: 2026-12-30
"""

from alembic import op
import sqlalchemy as sa

revision = "b8e3f1a5c294"
down_revision = "d5f7a9c2e4b8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("task", sa.Column("deliverable_content", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("task", "deliverable_content")
