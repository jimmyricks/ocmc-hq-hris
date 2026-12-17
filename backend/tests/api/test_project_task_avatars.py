"""Avatar metadata embedded in project and task list rows."""

from __future__ import annotations

import pytest

from tests.api.test_project_task_api_20260723 import (  # noqa: F401
    _create_project,
    _create_tables,
    _create_task,
    _create_task_type,
    admin_id,
)


@pytest.mark.asyncio
async def test_project_and_task_rows_include_member_avatars(
    superuser_client,
    db_session,
    admin_id,
    record_id_factory,
):
    from sqlalchemy import select

    from app.core.framework.models.auth import User
    from tests.conftest import ADMIN_USERNAME

    admin = await db_session.scalar(select(User).where(User.username == ADMIN_USERNAME))
    assert admin is not None
    admin.avatar_path = "avatars/test/project-member.png"
    await db_session.flush()

    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(superuser_client, record_id_factory)
    task = await _create_task(superuser_client, project["id"], task_type["id"], record_id_factory)

    member_resp = await superuser_client.post(
        f"/api/project-tasks/projects/{project['id']}/members",
        json={"user_id": admin_id, "role": "manager"},
    )
    assert member_resp.status_code == 201, member_resp.text
    rate_resp = await superuser_client.post(
        "/api/payroll/rates",
        json={"task_type_id": task_type["id"], "user_id": admin_id, "rate": "100.00"},
    )
    assert rate_resp.status_code in (200, 201), rate_resp.text
    assign_resp = await superuser_client.post(
        f"/api/project-tasks/tasks/{task['id']}/assign",
        json={"user_id": admin_id},
    )
    assert assign_resp.status_code in (200, 201), assign_resp.text

    tasks_resp = await superuser_client.get(
        "/api/project-tasks/tasks",
        params={"project_id": project["id"]},
    )
    assert tasks_resp.status_code == 200, tasks_resp.text
    task_row = next(row for row in tasks_resp.json()["data"] if row["id"] == task["id"])
    assert task_row["assignee_name"] == "Administrator"
    assert task_row["assignee_avatar_url"] == "/uploads/avatars/test/project-member.png"

    projects_resp = await superuser_client.get("/api/project-tasks/projects")
    assert projects_resp.status_code == 200, projects_resp.text
    project_row = next(row for row in projects_resp.json()["data"] if row["id"] == project["id"])
    member = next(row for row in project_row["members"] if row["user_id"] == admin_id)
    assert member["name"] == "Administrator"
    assert member["avatar_url"] == "/uploads/avatars/test/project-member.png"
