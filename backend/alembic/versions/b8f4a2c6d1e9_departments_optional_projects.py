"""Departments replace workspace switching and projects become department-optional.

Revision ID: b8f4a2c6d1e9
Revises: 7c3d9e2a4b61
Create Date: 2026-12-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b8f4a2c6d1e9"
down_revision: Union[str, None] = "7c3d9e2a4b61"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_MUSIC_ID = "workspace-oc-music-school"
CLOTHING_ID = "workspace-oc-clothing"
WORKSPACE_TABLES = (
    "assistant_conversations",
    "attendance_record",
    "planner_event",
    "resource_booking",
    "schedule_series",
    "task",
    "workspace_resource",
    "workspace_team",
)
DEPARTMENTS = (
    ("workspace-one-heart", "One Heart Creative Studio", "one-heart-creative-studio", "#d946ef"),
    ("workspace-fourth-street", "4th Street Recording Studio", "fourth-street-recording-studio", "#0ea5e9"),
    (CLOTHING_ID, "OC Clothing", "oc-clothing", "#22c55e"),
    ("workspace-bahandi", "Bahandi Entertainment", "bahandi-entertainment", "#f97316"),
)


def _insert_workspace(bind, workspace_id: str, name: str, slug: str, color: str) -> None:
    bind.execute(
        sa.text(
            """
            INSERT INTO workspace (id, name, slug, color, timezone, is_active, created_at, updated_at)
            SELECT :id, :name, :slug, :color, 'UTC', true, now(), now()
            WHERE NOT EXISTS (SELECT 1 FROM workspace WHERE id = :id)
            """
        ),
        {"id": workspace_id, "name": name, "slug": slug, "color": color},
    )


def _move_references(bind, source_id: str, target_id: str) -> None:
    for table in WORKSPACE_TABLES:
        bind.execute(
            sa.text(f"UPDATE {table} SET workspace_id = :target WHERE workspace_id = :source"),
            {"source": source_id, "target": target_id},
        )
    bind.execute(
        sa.text("UPDATE project SET workspace_id = :target WHERE workspace_id = :source"),
        {"source": source_id, "target": target_id},
    )


def _drop_project_task_fk() -> None:
    op.drop_constraint("fk_task_project_workspace", "task", type_="foreignkey")


def _create_project_task_fk(onupdate: str | None = None) -> None:
    op.create_foreign_key(
        "fk_task_project_workspace",
        "task",
        "project",
        ["project_id", "workspace_id"],
        ["id", "workspace_id"],
        onupdate=onupdate,
    )


def upgrade() -> None:
    bind = op.get_bind()

    # Retire the music-school row as a separate visible department. Operational
    # records move to OC Clothing. Legacy workflow templates and membership rows
    # remain attached to the inactive row as historical reference; moving them
    # can violate default-workflow and membership uniqueness constraints.
    _insert_workspace(bind, CLOTHING_ID, "OC Clothing", "oc-clothing", "#22c55e")
    music_exists = bind.execute(
        sa.text("SELECT 1 FROM workspace WHERE id = :id"), {"id": OLD_MUSIC_ID}
    ).scalar()
    _drop_project_task_fk()
    if music_exists:
        _move_references(bind, OLD_MUSIC_ID, CLOTHING_ID)
        bind.execute(
            sa.text("UPDATE workspace SET is_active = false WHERE id = :id"),
            {"id": OLD_MUSIC_ID},
        )
    _create_project_task_fk(onupdate="CASCADE")

    # Normalize the externally visible department names, slugs, and colors.
    bind.execute(
        sa.text(
            """
            UPDATE workspace
            SET name = 'One Heart Creative Studio', slug = 'one-heart-creative-studio', color = '#d946ef'
            WHERE id = 'workspace-one-heart'
            """
        )
    )
    for workspace_id, name, slug, color in DEPARTMENTS:
        _insert_workspace(bind, workspace_id, name, slug, color)
        bind.execute(
            sa.text(
                """
                UPDATE workspace
                SET name = :name, slug = :slug, color = :color, is_active = true
                WHERE id = :id
                """
            ),
            {"id": workspace_id, "name": name, "slug": slug, "color": color},
        )


def downgrade() -> None:
    bind = op.get_bind()

    # Department merges are not losslessly reversible: after upgrade there is no
    # reliable way to distinguish rows that originally belonged to OC Clothing
    # from rows moved out of OC Music School. Reverse only the schema/visibility
    # changes rather than corrupting clothing records during a rollback.
    _drop_project_task_fk()
    _create_project_task_fk()
    bind.execute(
        sa.text("UPDATE workspace SET is_active = true WHERE id = :id"),
        {"id": OLD_MUSIC_ID},
    )
