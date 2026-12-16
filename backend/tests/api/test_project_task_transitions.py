"""Transition tests for the membership-authorized task actions.

Assign, submit, and approve are gated by project/workspace membership rather
than a blanket entity permission (decisions.md, item A2). These tests pin who
may perform each transition.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.roles import RoleCode
from app.core.seeds.permissions import seed_entity_permissions
from app.core.seeds.roles import seed_roles
from app.core.security import open_session
from app.modules.project_tasks.models import ProjectMember
from app.modules.workspaces.models import WorkspaceMembership
from tests.api.test_project_task_api_20260723 import (  # noqa: F401
    _create_project,
    _create_tables,
    _create_task,
    _create_task_type,
    admin_id,
)

WORKSPACE = "workspace-oc-clothing"


@pytest_asyncio.fixture
async def seeded(db_session):
    await seed_roles(db_session)
    await seed_entity_permissions(db_session)


async def _role(db_session, code: RoleCode) -> Role:
    return await db_session.scalar(select(Role).where(Role.code == code.value))


async def _actor(
    db_session,
    role_code: RoleCode | None,
    *,
    membership_role: str = "supervisor",
    project_id: str | None = None,
    project_role: str | None = None,
) -> dict[str, str]:
    """A signed-in user with an optional built-in role and workspace/project membership."""
    suffix = uuid4().hex[:8]
    user = User(
        id=str(uuid4()),
        username=f"actor-{suffix}",
        email=f"actor-{suffix}@example.com",
        full_name="Actor",
        hashed_password="unused",
        is_active=True,
        is_superuser=False,
    )
    if role_code is not None:
        user.roles.append(await _role(db_session, role_code))
    db_session.add(user)
    await db_session.flush()
    db_session.add(
        WorkspaceMembership(
            id=str(uuid4()),
            workspace_id=WORKSPACE,
            user_id=user.id,
            membership_role=membership_role,
            is_home=True,
            is_active=True,
        )
    )
    if project_id and project_role:
        db_session.add(
            ProjectMember(
                id=str(uuid4()),
                project_id=project_id,
                user_id=user.id,
                role=project_role,
                is_active=True,
            )
        )
    tokens = await open_session(db_session, user)
    await db_session.commit()
    return {
        "Authorization": f"Bearer {tokens.access_token}",
        "X-Workspace-ID": WORKSPACE,
        "user_id": user.id,
    }


async def _project_with_task(
    superuser_client, admin_id, record_id_factory, manager_id=None
):
    project = await _create_project(
        superuser_client, admin_id, record_id_factory, manager_id=manager_id or admin_id
    )
    task_type = await _create_task_type(superuser_client, record_id_factory)
    task = await _create_task(
        superuser_client, project["id"], task_type["id"], record_id_factory
    )
    await superuser_client.post(
        "/api/payroll/rates",
        json={
            "task_type_id": task_type["id"],
            "user_id": admin_id,
            "rate": "100.00",
        },
    )
    return project, task_type, task


@pytest.mark.asyncio
async def test_project_member_employee_can_create_task(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(superuser_client, record_id_factory)
    member = await _actor(
        db_session,
        RoleCode.EMPLOYEE,
        membership_role="member",
        project_id=project["id"],
        project_role="member",
    )

    response = await superuser_client.post(
        "/api/project-tasks/tasks",
        json={
            "project_id": project["id"],
            "task_type_id": task_type["id"],
            "title": f"Employee task {record_id_factory('task')}",
        },
        headers={k: v for k, v in member.items() if k != "user_id"},
    )

    assert response.status_code == 200
    task = response.json()["data"]
    assert task["created_by"] == member["user_id"]
    assert task["status"] == "to_do"
    assert task["workspace_id"] == WORKSPACE


@pytest.mark.asyncio
async def test_employee_without_project_membership_cannot_create_task(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(superuser_client, record_id_factory)
    outsider = await _actor(
        db_session,
        RoleCode.EMPLOYEE,
        membership_role="member",
    )

    response = await superuser_client.post(
        "/api/project-tasks/tasks",
        json={
            "project_id": project["id"],
            "task_type_id": task_type["id"],
            "title": f"Outsider task {record_id_factory('task')}",
        },
        headers={k: v for k, v in outsider.items() if k != "user_id"},
    )

    assert response.status_code == 403


async def _rate_for(superuser_client, task_type_id, user_id):
    return await superuser_client.post(
        "/api/payroll/rates",
        json={"task_type_id": task_type_id, "user_id": user_id, "rate": "100.00"},
    )


async def _add_member(superuser_client, project_id, user_id, role="member"):
    resp = await superuser_client.post(
        f"/api/project-tasks/projects/{project_id}/members",
        json={"user_id": user_id, "role": role},
    )
    assert resp.status_code == 201, resp.text


@pytest.mark.asyncio
async def test_workspace_supervisor_assigns_a_project_member(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    project, task_type, task = await _project_with_task(
        superuser_client, admin_id, record_id_factory
    )
    supervisor = await _actor(db_session, RoleCode.EMPLOYEE)
    await _add_member(superuser_client, project["id"], supervisor["user_id"])
    await _rate_for(superuser_client, task_type["id"], supervisor["user_id"])

    response = await superuser_client.post(
        f"/api/project-tasks/tasks/{task['id']}/assign",
        json={"user_id": supervisor["user_id"]},
        headers={k: v for k, v in supervisor.items() if k != "user_id"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["user_id"] == supervisor["user_id"]


@pytest.mark.asyncio
async def test_project_manager_member_assigns_another_member(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    project, task_type, task = await _project_with_task(
        superuser_client, admin_id, record_id_factory
    )
    manager = await _actor(
        db_session,
        RoleCode.EMPLOYEE,
        project_id=project["id"],
        project_role="manager",
    )
    assignee = await _actor(db_session, RoleCode.EMPLOYEE, membership_role="member")
    await _add_member(superuser_client, project["id"], assignee["user_id"])
    await _rate_for(superuser_client, task_type["id"], assignee["user_id"])

    response = await superuser_client.post(
        f"/api/project-tasks/tasks/{task['id']}/assign",
        json={"user_id": assignee["user_id"]},
        headers={k: v for k, v in manager.items() if k != "user_id"},
    )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_plain_member_cannot_assign_tasks_to_others(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    project, task_type, task = await _project_with_task(
        superuser_client, admin_id, record_id_factory
    )
    member = await _actor(
        db_session,
        RoleCode.EMPLOYEE,
        membership_role="member",
        project_id=project["id"],
        project_role="member",
    )
    other = await _actor(db_session, RoleCode.EMPLOYEE, membership_role="member")
    await _add_member(superuser_client, project["id"], other["user_id"])
    await _rate_for(superuser_client, task_type["id"], other["user_id"])

    response = await superuser_client.post(
        f"/api/project-tasks/tasks/{task['id']}/assign",
        json={"user_id": other["user_id"]},
        headers={k: v for k, v in member.items() if k != "user_id"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_member_can_self_assign_an_project_task(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    project, task_type, task = await _project_with_task(
        superuser_client, admin_id, record_id_factory
    )
    member = await _actor(
        db_session,
        RoleCode.EMPLOYEE,
        membership_role="member",
        project_id=project["id"],
        project_role="member",
    )
    await _rate_for(superuser_client, task_type["id"], member["user_id"])

    response = await superuser_client.post(
        f"/api/project-tasks/tasks/{task['id']}/assign",
        json={"user_id": member["user_id"]},
        headers={k: v for k, v in member.items() if k != "user_id"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["user_id"] == member["user_id"]


async def _assigned_to(
    superuser_client, admin_id, record_id_factory, assignee_headers, manager_id=None
):
    """Create a task assigned to the actor; return (task, assignment_id)."""
    project, task_type, task = await _project_with_task(
        superuser_client, admin_id, record_id_factory, manager_id=manager_id
    )
    user_id = assignee_headers["user_id"]
    await _add_member(
        superuser_client, project["id"], user_id, role="member"
    )
    await _rate_for(superuser_client, task_type["id"], user_id)
    assign = await superuser_client.post(
        f"/api/project-tasks/tasks/{task['id']}/assign",
        json={"user_id": user_id},
    )
    assert assign.status_code == 200, assign.text
    assignments = (
        await superuser_client.get(f"/api/project-tasks/tasks/{task['id']}/assignments")
    ).json()["data"]
    return task, assignments[0]["id"]


@pytest.mark.asyncio
async def test_assignee_submits_work(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    assignee = await _actor(db_session, RoleCode.EMPLOYEE, membership_role="member")
    _, assignment_id = await _assigned_to(
        superuser_client, admin_id, record_id_factory, assignee
    )

    response = await superuser_client.post(
        "/api/project-tasks/submissions",
        json={
            "task_assignment_id": assignment_id,
            "external_link": "https://example.com/done",
        },
        headers={k: v for k, v in assignee.items() if k != "user_id"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["version"] == 1


@pytest.mark.asyncio
async def test_hr_cannot_submit_work(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    assignee = await _actor(db_session, RoleCode.HR, membership_role="member")
    _, assignment_id = await _assigned_to(
        superuser_client, admin_id, record_id_factory, assignee
    )

    response = await superuser_client.post(
        "/api/project-tasks/submissions",
        json={
            "task_assignment_id": assignment_id,
            "external_link": "https://example.com/done",
        },
        headers={k: v for k, v in assignee.items() if k != "user_id"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_non_member_cannot_submit_work(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    # Assign to the admin, then have a non-member employee try to submit.
    project, task_type, task = await _project_with_task(
        superuser_client, admin_id, record_id_factory
    )
    await _add_member(superuser_client, project["id"], admin_id)
    await _rate_for(superuser_client, task_type["id"], admin_id)
    await superuser_client.post(
        f"/api/project-tasks/tasks/{task['id']}/assign",
        json={"user_id": admin_id},
    )
    assignment_id = (
        await superuser_client.get(f"/api/project-tasks/tasks/{task['id']}/assignments")
    ).json()["data"][0]["id"]

    outsider = await _actor(db_session, RoleCode.EMPLOYEE, membership_role="member")
    response = await superuser_client.post(
        "/api/project-tasks/submissions",
        json={
            "task_assignment_id": assignment_id,
            "external_link": "https://example.com/done",
        },
        headers={k: v for k, v in outsider.items() if k != "user_id"},
    )

    assert response.status_code == 403


async def _submitted_task(
    superuser_client, admin_id, record_id_factory, db_session, manager_id=None
):
    """A task with an active assignment and one submitted revision."""
    assignee = await _actor(db_session, RoleCode.EMPLOYEE, membership_role="member")
    task, assignment_id = await _assigned_to(
        superuser_client, admin_id, record_id_factory, assignee, manager_id=manager_id
    )
    submission = await superuser_client.post(
        "/api/project-tasks/submissions",
        json={
            "task_assignment_id": assignment_id,
            "external_link": "https://example.com/review",
        },
        headers={k: v for k, v in assignee.items() if k != "user_id"},
    )
    assert submission.status_code == 200, submission.text
    return task, submission.json()["data"]["id"], assignee


@pytest.mark.asyncio
async def test_project_manager_approves_a_submission(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    task, submission_id, _ = await _submitted_task(
        superuser_client, admin_id, record_id_factory, db_session
    )
    project_id = task["project_id"]
    reviewer = await _actor(
        db_session,
        RoleCode.EMPLOYEE,
        project_id=project_id,
        project_role="manager",
    )

    response = await superuser_client.post(
        f"/api/project-tasks/submissions/{submission_id}/approve",
        json={"decision": "approved", "remarks": "LGTM"},
        headers={k: v for k, v in reviewer.items() if k != "user_id"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["decision"] == "approved"


@pytest.mark.asyncio
async def test_admin_cannot_approve_without_project_manager_role(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    project_manager = await _actor(db_session, RoleCode.EMPLOYEE)
    _, submission_id, _ = await _submitted_task(
        superuser_client,
        admin_id,
        record_id_factory,
        db_session,
        manager_id=project_manager["user_id"],
    )

    response = await superuser_client.post(
        f"/api/project-tasks/submissions/{submission_id}/approve",
        json={"decision": "approved"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_project_manager_can_approve_a_submission(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    _, submission_id, _ = await _submitted_task(
        superuser_client, admin_id, record_id_factory, db_session
    )

    response = await superuser_client.post(
        f"/api/project-tasks/submissions/{submission_id}/approve",
        json={"decision": "approved", "remarks": "Project manager review"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["decision"] == "approved"


@pytest.mark.asyncio
async def test_assignee_cannot_approve_their_own_submission(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    _, submission_id, assignee = await _submitted_task(
        superuser_client, admin_id, record_id_factory, db_session
    )

    response = await superuser_client.post(
        f"/api/project-tasks/submissions/{submission_id}/approve",
        json={"decision": "approved"},
        headers={k: v for k, v in assignee.items() if k != "user_id"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_plain_member_cannot_approve_a_submission(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    task, submission_id, _ = await _submitted_task(
        superuser_client, admin_id, record_id_factory, db_session
    )
    reviewer = await _actor(
        db_session,
        RoleCode.EMPLOYEE,
        membership_role="member",
        project_id=task["project_id"],
        project_role="member",
    )

    response = await superuser_client.post(
        f"/api/project-tasks/submissions/{submission_id}/approve",
        json={"decision": "approved"},
        headers={k: v for k, v in reviewer.items() if k != "user_id"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_global_supervisor_approves_a_submission(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    """Supervisors (project_manager role) review work even outside project membership."""
    _, submission_id, _ = await _submitted_task(
        superuser_client, admin_id, record_id_factory, db_session
    )
    reviewer = await _actor(db_session, RoleCode.PROJECT_MANAGER)

    response = await superuser_client.post(
        f"/api/project-tasks/submissions/{submission_id}/approve",
        json={"decision": "approved", "remarks": "Supervisor review"},
        headers={k: v for k, v in reviewer.items() if k != "user_id"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["decision"] == "approved"


@pytest.mark.asyncio
async def test_plain_employee_cannot_approve_a_submission(
    superuser_client, admin_id, record_id_factory, db_session, seeded
):
    _, submission_id, _ = await _submitted_task(
        superuser_client, admin_id, record_id_factory, db_session
    )
    reviewer = await _actor(db_session, RoleCode.EMPLOYEE, membership_role="member")

    response = await superuser_client.post(
        f"/api/project-tasks/submissions/{submission_id}/approve",
        json={"decision": "approved"},
        headers={k: v for k, v in reviewer.items() if k != "user_id"},
    )

    assert response.status_code == 403
