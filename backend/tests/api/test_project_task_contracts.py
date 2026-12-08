"""HTTP contract tests for project_tasks endpoints not covered elsewhere.

These pin the current response shapes before the Phase 1 rewrite. They use
the Administrator client as assignee and reviewer, and a plain user with no
roles as the negative case.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from app.core.framework.models.auth import User
from app.core.security import open_session
from tests.api.test_project_task_api_20260723 import _create_tables, admin_id  # noqa: F401


async def _assigned_task(superuser_client, admin_id, record_id_factory):
    project = (
        await superuser_client.post(
            "/api/entity/project",
            json={"data": {"name": f"Project-{record_id_factory('proj')}", "manager_id": admin_id}},
        )
    ).json()["data"]
    await superuser_client.post("/api/entity/project_member", json={"data": {"project_id": project["id"], "user_id": admin_id}})
    task_type = (
        await superuser_client.post(
            "/api/entity/task_type",
            json={"data": {"name": f"TaskType-{record_id_factory('tt')}", "unit": "per_task"}},
        )
    ).json()["data"]
    await superuser_client.post("/api/payroll/rates", json={"task_type_id": task_type["id"], "user_id": admin_id, "rate": "100.00"})
    task_id = (
        await superuser_client.post(
            "/api/project-tasks/tasks",
            json={
                "project_id": project["id"],
                "task_type_id": task_type["id"],
                "title": f"Task-{record_id_factory('task')}",
            },
        )
    ).json()["data"]["id"]
    await superuser_client.post(f"/api/project-tasks/tasks/{task_id}/assign", json={"user_id": admin_id})
    assignments = (
        await superuser_client.get(f"/api/project-tasks/tasks/{task_id}/assignments")
    ).json()["data"]["data"]
    return task_id, assignments[0]["id"]


@pytest.mark.asyncio
async def test_my_tasks_includes_the_assigned_task(superuser_client, admin_id, record_id_factory):
    task_id, _ = await _assigned_task(superuser_client, admin_id, record_id_factory)

    response = await superuser_client.get("/api/project-tasks/my-tasks", params={"status": "all"})

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert task_id in {row["id"] for row in response.json()["data"]}


@pytest.mark.asyncio
async def test_submission_is_summarised_and_readable_as_deliverable(superuser_client, admin_id, record_id_factory):
    task_id, assignment_id = await _assigned_task(superuser_client, admin_id, record_id_factory)
    link = "https://example.com/work-item"

    submitted = await superuser_client.post(
        "/api/project-tasks/submissions",
        json={"task_assignment_id": assignment_id, "external_link": link},
    )
    deliverable = await superuser_client.get(f"/api/project-tasks/tasks/{task_id}/deliverable")
    summaries = await superuser_client.post(
        "/api/project-tasks/tasks/summaries", json={"task_ids": [task_id]}
    )

    assert submitted.json()["status"] == "success"
    assert deliverable.json()["status"] == "success"
    summary = summaries.json()["data"][task_id]
    assert summary["assignee_user_id"] == admin_id
    assert summary["has_deliverable"] is True
    assert summary["deliverable_url"] == link


@pytest.mark.asyncio
async def test_user_without_roles_cannot_submit_work(superuser_client, admin_id, record_id_factory, db_session, client):
    _, assignment_id = await _assigned_task(superuser_client, admin_id, record_id_factory)
    outsider = User(
        id=str(uuid4()),
        username=f"outsider-{uuid4().hex[:8]}",
        email=f"outsider-{uuid4().hex[:8]}@example.com",
        full_name="Outsider",
        hashed_password="unused",
        is_active=True,
    )
    db_session.add(outsider)
    tokens = await open_session(db_session, outsider)
    await db_session.commit()

    response = await client.post(
        "/api/project-tasks/submissions",
        json={"task_assignment_id": assignment_id, "external_link": "https://example.com/x"},
        headers={"Authorization": f"Bearer {tokens.access_token}"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_approval_records_the_decision(superuser_client, admin_id, record_id_factory):
    _, assignment_id = await _assigned_task(superuser_client, admin_id, record_id_factory)
    submission = (
        await superuser_client.post(
            "/api/project-tasks/submissions",
            json={"task_assignment_id": assignment_id, "external_link": "https://example.com/y"},
        )
    ).json()["data"]

    response = await superuser_client.post(
        f"/api/project-tasks/submissions/{submission['id']}/approve",
        json={"decision": "approved", "remarks": "Looks good"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["data"]["decision"] == "approved"


@pytest.mark.asyncio
async def test_approval_rejects_an_unknown_decision(superuser_client, admin_id, record_id_factory):
    _, assignment_id = await _assigned_task(superuser_client, admin_id, record_id_factory)
    submission = (
        await superuser_client.post(
            "/api/project-tasks/submissions",
            json={"task_assignment_id": assignment_id, "external_link": "https://example.com/z"},
        )
    ).json()["data"]

    response = await superuser_client.post(
        f"/api/project-tasks/submissions/{submission['id']}/approve",
        json={"decision": "maybe"},
    )

    # Changed on purpose: the decision is a typed enum (ApprovalDecision), so an unknown value is a
    # request validation error (422), not a 400. The frontend sends only the three enum values.
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_eligibility_lists_assigned_user_and_task_type_pairs(superuser_client):
    response = await superuser_client.get("/api/project-tasks/eligibility")

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert isinstance(response.json()["data"], list)


@pytest.mark.asyncio
async def test_task_list_returns_summaries_in_the_same_response(superuser_client, admin_id, record_id_factory):
    task_id, _ = await _assigned_task(superuser_client, admin_id, record_id_factory)

    response = await superuser_client.get("/api/project-tasks/tasks", params={"states": ["draft_assigned", "in_progress"]})

    assert response.status_code == 200
    payload = response.json()
    assert task_id in {row["id"] for row in payload["data"]}
    assert payload["summaries"][task_id]["assignee_user_id"] == admin_id
    assert "pay_amount" not in payload["data"][0]


@pytest.mark.asyncio
async def test_task_list_refuses_user_without_task_read_permission(db_session, client, superuser_client, admin_id, record_id_factory):
    await _assigned_task(superuser_client, admin_id, record_id_factory)
    outsider = User(
        id=str(uuid4()),
        username=f"outsider-{uuid4().hex[:8]}",
        email=f"outsider-{uuid4().hex[:8]}@example.com",
        full_name="Outsider",
        hashed_password="unused",
        is_active=True,
    )
    db_session.add(outsider)
    tokens = await open_session(db_session, outsider)
    await db_session.commit()

    response = await client.get(
        "/api/project-tasks/tasks",
        headers={"Authorization": f"Bearer {tokens.access_token}"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_task_detail_returns_the_task_without_pay_fields(superuser_client, admin_id, record_id_factory):
    task_id, _ = await _assigned_task(superuser_client, admin_id, record_id_factory)

    response = await superuser_client.get(f"/api/project-tasks/tasks/{task_id}")

    assert response.status_code == 200
    assert response.json()["data"]["id"] == task_id
    assert "pay_amount" not in response.json()["data"]


@pytest.mark.asyncio
async def test_task_detail_is_404_for_an_unknown_id(superuser_client):
    response = await superuser_client.get("/api/project-tasks/tasks/does-not-exist")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_task_patch_updates_editable_fields(superuser_client, admin_id, record_id_factory):
    task_id, _ = await _assigned_task(superuser_client, admin_id, record_id_factory)

    response = await superuser_client.patch(
        f"/api/project-tasks/tasks/{task_id}",
        json={"title": "Renamed task", "priority": "high"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["title"] == "Renamed task"
    assert response.json()["data"]["priority"] == "high"


@pytest.mark.asyncio
async def test_task_patch_refuses_status_changes(superuser_client, admin_id, record_id_factory):
    task_id, _ = await _assigned_task(superuser_client, admin_id, record_id_factory)

    response = await superuser_client.patch(
        f"/api/project-tasks/tasks/{task_id}",
        json={"status": "approved"},
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_task_patch_is_refused_without_update_permission(db_session, client, superuser_client, admin_id, record_id_factory):
    task_id, _ = await _assigned_task(superuser_client, admin_id, record_id_factory)
    outsider = User(
        id=str(uuid4()),
        username=f"outsider-{uuid4().hex[:8]}",
        email=f"outsider-{uuid4().hex[:8]}@example.com",
        full_name="Outsider",
        hashed_password="unused",
        is_active=True,
    )
    db_session.add(outsider)
    tokens = await open_session(db_session, outsider)
    await db_session.commit()

    response = await client.patch(
        f"/api/project-tasks/tasks/{task_id}",
        json={"title": "Hijacked"},
        headers={"Authorization": f"Bearer {tokens.access_token}"},
    )

    assert response.status_code == 403
