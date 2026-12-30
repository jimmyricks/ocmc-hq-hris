"""Role-aware dashboard attention aggregation API tests."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.framework.models.infrastructure import WorkflowLedger
from app.core.roles import RoleCode
from app.core.security import hash_password, open_session
from app.core.seeds.permissions import seed_entity_permissions
from app.core.seeds.roles import seed_roles
from app.modules.identity_hr.models import AttendanceCorrectionRequest, AttendanceRecord
from app.modules.payroll.models import PayrollPeriod, PayrollRun, PayrollRunTask
from app.modules.project_tasks.models import (
    Project,
    ProjectMember,
    Task,
    TaskAssignment,
    TaskType,
)
from app.modules.workspaces.services import WorkspaceService

WORKSPACE_ID = "workspace-oc-clothing"


@pytest_asyncio.fixture
async def seeded(db_session):
    await seed_roles(db_session)
    await seed_entity_permissions(db_session)
    await WorkspaceService.seed_defaults(db_session)
    await db_session.commit()


async def _user(db_session, role: RoleCode) -> User:
    suffix = uuid4().hex[:8]
    role_row = await db_session.scalar(select(Role).where(Role.code == role.value))
    user = User(
        id=str(uuid4()),
        username=f"attention-{suffix}",
        email=f"attention-{suffix}@example.com",
        full_name=f"Attention User {suffix}",
        hashed_password=hash_password("secret-password-123"),
        is_active=True,
        is_superuser=False,
    )
    user.roles.append(role_row)
    db_session.add(user)
    await db_session.flush()
    return user


async def _headers(db_session, user: User) -> dict[str, str]:
    tokens = await open_session(db_session, user)
    await db_session.commit()
    return {"Authorization": f"Bearer {tokens.access_token}"}


async def _project(db_session, manager: User) -> Project:
    project = Project(
        id=str(uuid4()),
        name=f"Attention Project {uuid4().hex[:6]}",
        workspace_id=WORKSPACE_ID,
        manager_id=manager.id,
        status="active",
        project_type="general",
    )
    db_session.add(project)
    await db_session.flush()
    return project


async def _task_type(db_session) -> TaskType:
    task_type = TaskType(
        id=str(uuid4()),
        name=f"Attention Task Type {uuid4().hex[:6]}",
        unit="per_task",
        requires_approval=True,
        submission_mode="link",
    )
    db_session.add(task_type)
    await db_session.flush()
    return task_type


async def _task(
    db_session,
    project: Project,
    task_type: TaskType,
    *,
    status: str,
    assignee: User | None = None,
    due_date: datetime | None = None,
    approved: bool = False,
) -> Task:
    task = Task(
        id=str(uuid4()),
        workspace_id=WORKSPACE_ID,
        project_id=project.id,
        task_type_id=task_type.id,
        title=f"Attention Task {uuid4().hex[:6]}",
        status=status,
        priority="medium",
        due_date=due_date,
    )
    if approved:
        task.approved_at = datetime.utcnow()
        task.pay_amount = Decimal("100.00")
    db_session.add(task)
    await db_session.flush()
    if assignee is not None:
        db_session.add(
            TaskAssignment(
                id=str(uuid4()),
                task_id=task.id,
                user_id=assignee.id,
                idx=0,
                is_active=True,
                status="active",
            )
        )
        await db_session.flush()
    return task


def _queue_map(data: dict) -> dict[str, dict]:
    return {queue["key"]: queue for queue in data["queues"]}


@pytest.mark.asyncio
async def test_employee_attention_contains_actionable_assigned_tasks_only(
    seeded, db_session, client
):
    manager = await _user(db_session, RoleCode.PROJECT_MANAGER)
    employee = await _user(db_session, RoleCode.EMPLOYEE)
    project = await _project(db_session, manager)
    task_type = await _task_type(db_session)
    now = datetime.utcnow()
    overdue = await _task(
        db_session,
        project,
        task_type,
        status="in_progress",
        assignee=employee,
        due_date=now - timedelta(days=1),
    )
    due_soon = await _task(
        db_session,
        project,
        task_type,
        status="to_do",
        assignee=employee,
        due_date=now + timedelta(days=2),
    )
    revised = await _task(
        db_session,
        project,
        task_type,
        status="in_progress",
        assignee=employee,
        due_date=now + timedelta(days=5),
    )
    db_session.add(
        WorkflowLedger(
            entity_type="task",
            record_id=revised.id,
            previous_state="for_review",
            next_state="in_progress",
            action="revise",
            changed_by=manager.id,
        )
    )
    awaiting_review = await _task(
        db_session,
        project,
        task_type,
        status="for_review",
        assignee=employee,
    )
    someone_elses = await _task(
        db_session,
        project,
        task_type,
        status="to_do",
        assignee=manager,
    )
    completed = await _task(
        db_session,
        project,
        task_type,
        status="approved",
        assignee=employee,
    )
    await db_session.commit()

    response = await client.get(
        "/api/dashboard/attention?task_limit=2",
        headers=await _headers(db_session, employee),
    )

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    queues = _queue_map(data)
    assert list(queues) == ["assigned_tasks"]
    assert queues["assigned_tasks"]["kind"] == "task"
    assert queues["assigned_tasks"]["count"] == 3
    assert data["task_count"] == 3
    assert data["hr_count"] == 0
    assert data["total_count"] == 3
    assert data["action_queue_key"] == "assigned_tasks"
    assert "states=to_do" in data["action_href"]
    assert "states=in_progress" in data["action_href"]
    assert "states=for_review" not in data["action_href"]

    items = data["task_items"]
    assert [item["task"]["id"] for item in items] == [revised.id, overdue.id]
    assert [item["reason"] for item in items] == ["revision", "overdue"]
    excluded_ids = {awaiting_review.id, someone_elses.id, completed.id}
    assert excluded_ids.isdisjoint({item["task"]["id"] for item in items})


@pytest.mark.asyncio
async def test_supervisor_attention_combines_managed_reviews_and_personal_tasks(
    seeded, db_session, client
):
    manager = await _user(db_session, RoleCode.PROJECT_MANAGER)
    stranger = await _user(db_session, RoleCode.PROJECT_MANAGER)
    employee = await _user(db_session, RoleCode.EMPLOYEE)
    own_project = await _project(db_session, manager)
    foreign_project = await _project(db_session, stranger)
    task_type = await _task_type(db_session)
    review = await _task(
        db_session, own_project, task_type, status="for_review", assignee=employee
    )
    foreign_review = await _task(
        db_session, foreign_project, task_type, status="for_review", assignee=employee
    )
    personal = await _task(
        db_session, own_project, task_type, status="in_progress", assignee=manager
    )
    await db_session.commit()

    response = await client.get(
        "/api/dashboard/attention", headers=await _headers(db_session, manager)
    )

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    queues = _queue_map(data)
    assert queues["task_reviews"]["count"] == 1
    assert queues["assigned_tasks"]["count"] == 1
    assert data["task_count"] == 2
    assert data["action_queue_key"] == "task_reviews"
    assert data["action_href"] == "/project/all?states=for_review"
    assert [item["task"]["id"] for item in data["task_items"]] == [
        review.id,
        personal.id,
    ]
    assert [item["reason"] for item in data["task_items"]] == ["review", "open"]
    assert foreign_review.id not in {
        item["task"]["id"] for item in data["task_items"]
    }


@pytest.mark.asyncio
async def test_admin_attention_includes_review_tasks_across_projects(
    seeded, db_session, client
):
    admin = await _user(db_session, RoleCode.ADMINISTRATOR)
    manager = await _user(db_session, RoleCode.PROJECT_MANAGER)
    other_manager = await _user(db_session, RoleCode.PROJECT_MANAGER)
    employee = await _user(db_session, RoleCode.EMPLOYEE)
    first_project = await _project(db_session, manager)
    second_project = await _project(db_session, other_manager)
    task_type = await _task_type(db_session)
    first_review = await _task(
        db_session, first_project, task_type, status="for_review", assignee=employee
    )
    second_review = await _task(
        db_session, second_project, task_type, status="for_review", assignee=employee
    )
    await db_session.commit()

    response = await client.get(
        "/api/dashboard/attention", headers=await _headers(db_session, admin)
    )

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    queues = _queue_map(data)
    assert queues["task_reviews"]["count"] == 2
    assert data["action_queue_key"] == "task_reviews"
    assert {item["task"]["id"] for item in data["task_items"]} == {
        first_review.id,
        second_review.id,
    }


@pytest.mark.asyncio
async def test_project_member_manager_attention_includes_managed_project_reviews(
    seeded, db_session, client
):
    owner = await _user(db_session, RoleCode.PROJECT_MANAGER)
    member_manager = await _user(db_session, RoleCode.EMPLOYEE)
    employee = await _user(db_session, RoleCode.EMPLOYEE)
    project = await _project(db_session, owner)
    db_session.add(
        ProjectMember(
            id=str(uuid4()),
            project_id=project.id,
            user_id=member_manager.id,
            role="manager",
            is_active=True,
        )
    )
    task_type = await _task_type(db_session)
    review = await _task(
        db_session, project, task_type, status="for_review", assignee=employee
    )
    await db_session.commit()

    response = await client.get(
        "/api/dashboard/attention", headers=await _headers(db_session, member_manager)
    )

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    queues = _queue_map(data)
    assert queues["task_reviews"]["count"] == 1
    assert data["task_items"][0]["task"]["id"] == review.id
    assert data["task_items"][0]["reason"] == "review"


@pytest.mark.asyncio
async def test_hr_attention_contains_payroll_and_attendance_queues_without_task_access(
    seeded, db_session, client
):
    hr = await _user(db_session, RoleCode.HR)
    manager = await _user(db_session, RoleCode.PROJECT_MANAGER)
    employee = await _user(db_session, RoleCode.EMPLOYEE)
    project = await _project(db_session, manager)
    task_type = await _task_type(db_session)

    period = PayrollPeriod(
        id=str(uuid4()),
        label="Attention payroll period",
        period_type="bi_monthly",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 15),
        cutoff=date(2026, 1, 15),
        status="IN_REVIEW",
    )
    db_session.add(period)
    await db_session.flush()
    run = PayrollRun(
        id=str(uuid4()),
        payroll_period_id=period.id,
        employee_id=employee.id,
        is_monthly=True,
        is_task_based=True,
        base_rate_snapshot=Decimal("30000.00"),
        status="DRAFT",
        dtr_status="PENDING",
    )
    db_session.add(run)

    ready_task = await _task(
        db_session, project, task_type, status="approved", assignee=employee, approved=True
    )
    inclusion_task = await _task(
        db_session, project, task_type, status="approved", assignee=employee, approved=True
    )
    db_session.add(
        PayrollRunTask(payroll_run_id=run.id, task_id=inclusion_task.id, included=False)
    )

    started = datetime(2026, 1, 3, 9, 0, 0)
    ended = datetime(2026, 1, 3, 18, 0, 0)
    attendance = AttendanceRecord(
        id=str(uuid4()),
        user_id=employee.id,
        work_date=date(2026, 1, 3),
        kind="regular",
        status="pending",
        started_at=started,
        ended_at=ended,
    )
    db_session.add(attendance)
    await db_session.flush()
    db_session.add(
        AttendanceCorrectionRequest(
            id=str(uuid4()),
            attendance_record_id=attendance.id,
            user_id=employee.id,
            proposed_started_at=started,
            proposed_ended_at=ended,
            reason="Forgot to time out",
            status="pending",
        )
    )
    await db_session.commit()

    response = await client.get(
        "/api/dashboard/attention", headers=await _headers(db_session, hr)
    )

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    queues = _queue_map(data)
    assert queues["payroll_runs"]["kind"] == "hr"
    assert queues["payroll_runs"]["count"] == 1
    assert queues["payroll_task_inclusions"]["count"] == 1
    assert queues["payroll_ready_tasks"]["count"] == 1
    assert queues["attendance_records"]["count"] == 1
    assert queues["attendance_corrections"]["count"] == 1
    assert data["task_count"] == 0
    assert data["hr_count"] == 5
    assert data["total_count"] == 5
    assert data["task_items"] == []
    assert ready_task.id != inclusion_task.id
    assert data["action_queue_key"] == "payroll_runs"
    assert data["action_href"] == "/payroll"
