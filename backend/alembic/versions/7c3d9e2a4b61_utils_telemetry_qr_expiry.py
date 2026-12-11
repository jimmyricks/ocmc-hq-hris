"""Add utils telemetry fields and QR expiry.

Revision ID: 7c3d9e2a4b61
Revises: e1f4a5b6c7d8
Create Date: 2026-12-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "7c3d9e2a4b61"
down_revision: Union[str, None] = "e1f4a5b6c7d8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("qr_code", sa.Column("expires_at", sa.DateTime(), nullable=True))
    op.add_column("short_link_click", sa.Column("visitor_hash", sa.String(length=255), nullable=True))
    op.add_column("short_link_click", sa.Column("browser", sa.String(length=100), nullable=True))
    op.add_column("short_link_click", sa.Column("os", sa.String(length=100), nullable=True))
    op.add_column("short_link_click", sa.Column("device_type", sa.String(length=50), nullable=True))
    op.add_column("short_link_click", sa.Column("referrer_domain", sa.String(length=255), nullable=True))
    op.create_index("ix_qr_code_expires_at", "qr_code", ["expires_at"], unique=False)
    op.create_index("ix_short_link_click_link_clicked_at", "short_link_click", ["short_link_id", "clicked_at"], unique=False)
    op.create_index("ix_short_link_click_visitor_hash", "short_link_click", ["visitor_hash"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_short_link_click_visitor_hash", table_name="short_link_click")
    op.drop_index("ix_short_link_click_link_clicked_at", table_name="short_link_click")
    op.drop_index("ix_qr_code_expires_at", table_name="qr_code")
    op.drop_column("short_link_click", "referrer_domain")
    op.drop_column("short_link_click", "device_type")
    op.drop_column("short_link_click", "os")
    op.drop_column("short_link_click", "browser")
    op.drop_column("short_link_click", "visitor_hash")
    op.drop_column("qr_code", "expires_at")
