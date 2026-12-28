"""API tests for bulk task status updates.

Bulk start/submit/approve process each selected task independently: eligible
tasks move forward while ineligible ones report per-task errors.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from app.modules.project_tasks.models import Task
from tests.api.test_subtasks_api import (  # noqa: F401
    _create_tables,
    _auth_headers,
    _make_project,
    _make_project_member,
    _make_task_type,
    _make_user,
    _make_workspace_member,
)

pytestmark = pytest.mark.asyncio


async def _make_task(db_session, project, task_type, status="to_do", due=True):
    from app.modules.project_tasks.models import Task

    task = Task(
        id=f"task-{uuid4().hex[:12]}",
        project_id=project.id,
        workspace_id=project.workspace_id,
        task_type_id=task_type.id,
        title=f"Task {uuid4().hex[:6]}",
        status=status,
        due_date=datetime.utcnow() + timedelta(days=7) if due else None,
    )
    db_session.add(task)
    await db_session.flush()
    return task


async def _make_assignment(db_session, task, user):
    from app.modules.project_tasks.models import TaskAssignment

    assignment = TaskAssignment(
        id=str(uuid4()),
        task_id=task.id,
        user_id=user.id,
        idx=1,
        status="active",
        is_active=True,
    )
    db_session.add(assignment)
    await db_session.flush()
    return assignment


async def _setup_project(db_session, project_type="general"):
    from app.core.roles import RoleCode
    from app.core.seeds.workflows import seed_workflows

    await seed_workflows(db_session)
    manager = await _make_user(db_session, f"manager-{uuid4().hex[:6]}", RoleCode.EMPLOYEE)
    member = await _make_user(db_session, f"member-{uuid4().hex[:6]}", RoleCode.EMPLOYEE)
    for user in (manager, member):
        await _make_workspace_member(db_session, user)
    project = await _make_project(db_session, manager_id=manager.id, project_type=project_type)
    await _make_project_member(db_session, project, manager, role="manager")
    await _make_project_member(db_session, project, member)
    task_type = await _make_task_type(db_session)
    return manager, member, project, task_type


def _results_by_id(response):
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    return {row["task_id"]: row for row in data["results"]}, data


async def test_bulk_start_moves_eligible_tasks_and_reports_blockers(superuser_client, db_session):
    """To Do tasks with an assignee and due date start; tasks missing either fail independently."""
    manager, member, project, task_type = await _setup_project(db_session)
    ready = await _make_task(db_session, project, task_type)
    await _make_assignment(db_session, ready, member)
    no_due_date = await _make_task(db_session, project, task_type, due=False)
    await _make_assignment(db_session, no_due_date, member)
    no_assignee = await _make_task(db_session, project, task_type)
    await db_session.commit()
    ready_id, no_due_id, no_assignee_id = ready.id, no_due_date.id, no_assignee.id

    response = await superuser_client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [ready_id, no_due_id, no_assignee_id], "action": "start"},
    )
    results, data = _results_by_id(response)
    assert data["succeeded"] == 1
    assert data["failed"] == 2
    assert results[ready_id]["ok"] is True
    assert results[no_due_id]["ok"] is False
    assert "due date" in results[no_due_id]["error"]
    assert results[no_assignee_id]["ok"] is False
    assert "assignee" in results[no_assignee_id]["error"]

    await db_session.refresh(ready)
    await db_session.refresh(no_due_date)
    assert ready.status == "in_progress"
    assert no_due_date.status == "to_do"


async def test_bulk_submit_creates_empty_deliverable_submissions(superuser_client, db_session):
    """Bulk submit moves tasks to For Review even without links, bypassing the single-submit link rule."""
    from sqlalchemy import select

    from app.modules.project_tasks.models import TaskSubmission

    manager, member, project, task_type = await _setup_project(db_session)
    task = await _make_task(db_session, project, task_type, status="in_progress")
    assignment = await _make_assignment(db_session, task, member)
    wrong_state = await _make_task(db_session, project, task_type, status="to_do")
    await _make_assignment(db_session, wrong_state, member)
    await db_session.commit()
    task_id, wrong_state_id, assignment_id = task.id, wrong_state.id, assignment.id

    # The task type requires a link in single-submit mode; prove bulk bypasses it.
    assert (task_type.submission_mode or "link") == "link"

    response = await superuser_client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [task_id, wrong_state_id], "action": "submit"},
    )
    results, data = _results_by_id(response)
    assert data["succeeded"] == 1
    assert results[task_id]["ok"] is True
    assert results[wrong_state_id]["ok"] is False

    await db_session.refresh(task)
    assert task.status == "for_review"
    submission = await db_session.scalar(
        select(TaskSubmission).where(TaskSubmission.task_assignment_id == assignment_id)
    )
    assert submission is not None
    assert submission.external_link is None
    assert submission.status == "submitted"


async def test_bulk_submit_on_behalf_rules(db_session, superuser_client, client):
    """Only superusers submit on behalf; managers and members may not."""
    manager, member, project, task_type = await _setup_project(db_session)
    task = await _make_task(db_session, project, task_type, status="in_progress")
    await _make_assignment(db_session, task, member)
    outsider_task = await _make_task(db_session, project, task_type, status="in_progress")
    await _make_assignment(db_session, outsider_task, member)
    await db_session.commit()
    task_id, outsider_task_id = task.id, outsider_task.id

    # A plain member who is not the assignee cannot push the task forward.
    other = await _make_user(db_session, f"other-{uuid4().hex[:6]}")
    await _make_workspace_member(db_session, other)
    await _make_project_member(db_session, project, other)
    await db_session.commit()
    other_headers = await _auth_headers(db_session, other)

    denied = await client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [outsider_task_id], "action": "submit"},
        headers=other_headers,
    )
    results, data = _results_by_id(denied)
    assert data["succeeded"] == 0
    assert "assigned to you" in results[outsider_task_id]["error"]

    # The project manager cannot submit on behalf either: the submit
    # transition is restricted to project members by design.
    await db_session.refresh(manager)
    manager_headers = await _auth_headers(db_session, manager)
    manager_denied = await client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [task_id], "action": "submit"},
        headers=manager_headers,
    )
    results, data = _results_by_id(manager_denied)
    assert data["succeeded"] == 0
    assert results[task_id]["ok"] is False

    # A superuser may submit on behalf, mirroring the single-submission flow.
    allowed = await superuser_client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [task_id], "action": "submit"},
    )
    results, data = _results_by_id(allowed)
    assert data["succeeded"] == 1, results
    assert results[task_id]["ok"] is True


async def test_bulk_approve_approves_pending_submissions_without_remarks(superuser_client, client, db_session):
    """For Review tasks are approved without remarks; ineligible tasks report errors."""
    manager, member, project, task_type = await _setup_project(db_session)
    task = await _make_task(db_session, project, task_type, status="in_progress")
    await _make_assignment(db_session, task, member)
    idle = await _make_task(db_session, project, task_type, status="in_progress")
    await _make_assignment(db_session, idle, member)
    await db_session.commit()
    task_id, idle_id = task.id, idle.id

    rate = await superuser_client.post(
        "/api/payroll/rates",
        json={"task_type_id": task_type.id, "user_id": member.id, "rate": "100.00"},
    )
    assert rate.status_code in (200, 201), rate.text

    submit = await superuser_client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [task_id], "action": "submit"},
    )
    assert submit.json()["data"]["succeeded"] == 1

    # Approval is manager-only by design: the superuser is not the project
    # manager here, so the project manager performs the bulk approval.
    await db_session.refresh(manager)
    manager_headers = await _auth_headers(db_session, manager)
    response = await client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [task_id, idle_id], "action": "approve"},
        headers=manager_headers,
    )
    results, data = _results_by_id(response)
    assert data["succeeded"] == 1
    assert results[task_id]["ok"] is True
    assert results[idle_id]["ok"] is False
    assert "no submission" in results[idle_id]["error"].lower()

    await db_session.refresh(task)
    assert task.status == "approved"
    assert task.approved_at is not None


async def test_bulk_actions_skip_parent_songs_with_subtasks(superuser_client, db_session):
    """A song with subtasks cannot be bulk submitted or approved directly."""
    manager, member, project, task_type = await _setup_project(db_session, project_type="album_ep")
    song = await _make_task(db_session, project, task_type, status="in_progress")
    await _make_assignment(db_session, song, member)
    child = await _make_task(db_session, project, task_type, status="in_progress")
    child.parent_task_id = song.id
    await _make_assignment(db_session, child, member)
    await db_session.commit()
    song_id, child_id = song.id, child.id

    response = await superuser_client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [song_id, child_id], "action": "submit"},
    )
    results, data = _results_by_id(response)
    assert results[song_id]["ok"] is False
    assert "subtask" in results[song_id]["error"].lower()
    assert results[child_id]["ok"] is True


async def test_bulk_rejects_unknown_or_inaccessible_tasks(superuser_client, db_session):
    """Unknown task ids report a not-found error without blocking valid tasks."""
    manager, member, project, task_type = await _setup_project(db_session)
    task = await _make_task(db_session, project, task_type)
    await _make_assignment(db_session, task, member)
    await db_session.commit()
    task_id = task.id

    response = await superuser_client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [task_id, "task-does-not-exist"], "action": "start"},
    )
    results, data = _results_by_id(response)
    assert data["succeeded"] == 1
    assert results["task-does-not-exist"]["ok"] is False
    assert results["task-does-not-exist"]["error"] == "Task not found"


async def test_bulk_delete_removes_eligible_tasks_and_reports_blocked(superuser_client, db_session):
    """To Do tasks delete cleanly; tasks beyond In Progress or with subtasks report errors."""
    manager, member, project, task_type = await _setup_project(db_session)
    deletable = await _make_task(db_session, project, task_type, status="to_do")
    under_review = await _make_task(db_session, project, task_type, status="for_review")
    await db_session.commit()
    deletable_id, under_review_id = deletable.id, under_review.id

    response = await superuser_client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [deletable_id, under_review_id], "action": "delete"},
    )
    results, data = _results_by_id(response)
    assert data["succeeded"] == 1, results
    assert results[deletable_id]["ok"] is True
    assert results[under_review_id]["ok"] is False

    assert await db_session.get(Task, deletable_id) is None
    assert await db_session.get(Task, under_review_id) is not None


async def test_bulk_delete_requires_delete_permission(client, db_session):
    """Users without the task-delete permission are rejected before any task is touched."""
    manager, member, project, task_type = await _setup_project(db_session)
    task = await _make_task(db_session, project, task_type, status="to_do")
    await db_session.commit()
    task_id = task.id

    await db_session.refresh(member)
    member_headers = await _auth_headers(db_session, member)
    response = await client.post(
        "/api/project-tasks/tasks/bulk-status",
        json={"task_ids": [task_id], "action": "delete"},
        headers=member_headers,
    )
    assert response.status_code == 403
    assert await db_session.get(Task, task_id) is not None
