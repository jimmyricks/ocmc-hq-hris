from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.seeds import run_all_seeds
from app.modules.payroll.core_service import PayrollCoreService
from app.modules.payroll.models import PayrollPeriod
from app.modules.project_tasks.models import Task, TaskAssignment


def period(record_id_factory, start, end, label):
    return PayrollPeriod(
        id=record_id_factory("period"), label=label, period_type="bi_monthly",
        start_date=start, end_date=end, cutoff=end, status="OPEN",
    )


@pytest.mark.asyncio
async def test_payroll_permission_matrix(
    authenticated_client, authenticated_user, db_session, record_id_factory
):
    await run_all_seeds(db_session)
    actor_id = authenticated_user.id
    authenticated_user.is_superuser = False
    full_time = User(
        id=record_id_factory("user"), username=record_id_factory("login"),
        email=f"{record_id_factory('mail')}@example.test", full_name="Full Time",
        hashed_password="unused", is_active=True, is_monthly=True, is_task_based=False,
        base_rate=Decimal("30000.00"), rate_divisor=313, hours_per_day=Decimal("8.00"),
    )
    contractor = User(
        id=record_id_factory("user"), username=record_id_factory("login"),
        email=f"{record_id_factory('mail')}@example.test", full_name="Contractor",
        hashed_password="unused", is_active=True, is_monthly=False, is_task_based=True,
    )
    open_period = period(record_id_factory, date(2026, 3, 1), date(2026, 3, 15), "March 1-15")
    paid_period = period(record_id_factory, date(2026, 4, 1), date(2026, 4, 15), "April 1-15")
    task = Task(
        id=record_id_factory("task"), title="Approved deliverable", status="approved",
        pay_amount=Decimal("250.00"), approved_by=actor_id,
        approved_at=datetime(2026, 4, 10, 12, tzinfo=timezone.utc),
    )
    assignment = TaskAssignment(
        id=record_id_factory("assignment"), task_id=task.id, user_id=contractor.id,
        assigned_by=actor_id, assigned_at=datetime(2026, 4, 1), is_active=True, status="active",
    )
    db_session.add_all([full_time, contractor, open_period, paid_period])
    await db_session.flush()
    db_session.add_all([task, assignment])
    await db_session.flush()
    paid_runs = await PayrollCoreService.lock_period(db_session, paid_period.id, actor_id)
    contractor_run = next(run for run in paid_runs if run.employee_id == contractor.id)
    contractor_run_id = contractor_run.id
    await PayrollCoreService.set_tasks(db_session, contractor_run_id, actor_id, [{"task_id": task.id, "included": True}])
    await PayrollCoreService.approve_run(db_session, contractor_run_id, actor_id)
    await db_session.commit()

    async def as_role(name):
        seeded = await db_session.scalar(select(Role).where(Role.code == name))
        authenticated_user.roles = [seeded]
        await db_session.flush()

    await as_role("employee")
    assert (await authenticated_client.get("/api/payroll/hr/periods/overview")).status_code == 403
    assert (await authenticated_client.post("/api/payroll/periods", json={"start_date": "2026-06-01", "end_date": "2026-06-14"})).status_code == 403
    assert (await authenticated_client.post(f"/api/payroll/periods/{open_period.id}/lock")).status_code == 403
    assert (await authenticated_client.post(f"/api/payroll/runs/{contractor_run_id}/approve")).status_code == 403
    assert (await authenticated_client.post(f"/api/payroll/periods/{paid_period.id}/mark-paid")).status_code == 403
    assert (await authenticated_client.get(f"/api/payroll/runs/{contractor_run_id}")).status_code == 403

    await as_role("project_manager")
    assert (await authenticated_client.get("/api/payroll/hr/periods/overview")).status_code == 403
    assert (await authenticated_client.post(f"/api/payroll/periods/{open_period.id}/lock")).status_code == 403
    assert (await authenticated_client.post(f"/api/payroll/runs/{contractor_run_id}/approve")).status_code == 403
    assert (await authenticated_client.post(f"/api/payroll/periods/{paid_period.id}/mark-paid")).status_code == 403

    await as_role("hr")
    assert (await authenticated_client.get("/api/payroll/hr/periods/overview")).status_code == 200
    assert (await authenticated_client.post("/api/payroll/periods", json={"start_date": "2026-06-01", "end_date": "2026-06-14"})).status_code == 200
    assert (await authenticated_client.post(f"/api/payroll/periods/{open_period.id}/lock")).status_code == 200
    assert (await authenticated_client.post(f"/api/payroll/runs/{contractor_run_id}/approve")).status_code == 409
    assert (await authenticated_client.post(f"/api/payroll/periods/{paid_period.id}/mark-paid")).status_code == 409
