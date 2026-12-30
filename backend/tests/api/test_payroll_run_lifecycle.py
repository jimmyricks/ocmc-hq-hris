from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.api.app.payroll_runs import _hr, _viewer
from app.core.exceptions import ConflictError, ForbiddenError
from app.core.framework.models.auth import User
from app.modules.payroll.core_service import PayrollCoreService
from app.modules.payroll.services import PayrollService
from app.modules.payroll.models import (
    PayrollPeriod,
    PayrollRun,
    PayrollRunTask,
    Payslip,
    PayslipLine,
)
from app.modules.project_tasks.models import Task, TaskAssignment


def make_user(record_id_factory, name: str, *, base_rate=Decimal("30000.00")):
    user_id = record_id_factory("user")
    return User(
        id=user_id,
        username=record_id_factory("login"),
        email=f"{record_id_factory('mail')}@example.test",
        full_name=name,
        hashed_password="unused",
        is_active=True,
        is_monthly=True, is_task_based=False,
        base_rate=base_rate,
        rate_divisor=313,
        hours_per_day=Decimal("8.00"),
    )


def make_period(record_id_factory, status: str):
    return PayrollPeriod(
        id=record_id_factory("period"),
        label="March 1-15",
        period_type="bi_monthly",
        start_date=date(2026, 3, 1),
        end_date=date(2026, 3, 15),
        cutoff=date(2026, 3, 15),
        status=status,
    )


@pytest.mark.asyncio
async def test_lock_is_idempotent_and_snapshots_full_time_profile(
    db_session, authenticated_user, record_id_factory
):
    """Locking twice returns the original run and does not duplicate payroll."""
    employee = make_user(record_id_factory, "Payroll Employee")
    part_time_with_task = User(
        id=record_id_factory("user"),
        username=record_id_factory("login"),
        email=f"{record_id_factory('mail')}@example.test",
        full_name="Part-time Employee with Task",
        hashed_password="unused",
        is_active=True,
        is_monthly=False, is_task_based=True,
    )
    part_time_without_tasks = User(
        id=record_id_factory("user"),
        username=record_id_factory("login"),
        email=f"{record_id_factory('mail')}@example.test",
        full_name="Part-time Employee",
        hashed_password="unused",
        is_active=True,
        is_monthly=False, is_task_based=True,
    )
    period = make_period(record_id_factory, "OPEN")
    task = Task(
        id=record_id_factory("task"),
        title="Approved deliverable",
        status="approved",
        pay_amount=Decimal("250.00"),
        approved_by=authenticated_user.id,
        approved_at=datetime(2026, 3, 10, 12, tzinfo=timezone.utc),
    )
    assignment = TaskAssignment(
        id=record_id_factory("assignment"),
        task_id=task.id,
        user_id=part_time_with_task.id,
        assigned_by=authenticated_user.id,
        assigned_at=datetime(2026, 3, 1),
        is_active=True,
        status="active",
    )
    db_session.add_all([
        employee,
        part_time_with_task,
        part_time_without_tasks,
        period,
        task,
        assignment,
    ])
    await db_session.flush()

    first_runs = await PayrollService.generate_payroll(
        db_session, authenticated_user, period.id
    )
    second_runs = await PayrollCoreService.lock_period(
        db_session, period.id, authenticated_user.id
    )

    assert len(first_runs) == 2
    assert {run.id for run in second_runs} == {run.id for run in first_runs}
    full_time_run = next(run for run in first_runs if run.employee_id == employee.id)
    part_time_run = next(
        run for run in first_runs if run.employee_id == part_time_with_task.id
    )
    assert full_time_run.is_monthly and not full_time_run.is_task_based
    assert full_time_run.base_rate_snapshot == Decimal("30000.00")
    assert full_time_run.dtr_status == "PENDING"
    assert part_time_run.is_task_based and not part_time_run.is_monthly
    assert part_time_run.base_rate_snapshot is None
    assert part_time_run.dtr_status == "N/A"
    assert await db_session.get(Task, task.id) is not None
    locked_task = await db_session.get(Task, task.id)
    assert locked_task.payroll_period_id is None
    assert await db_session.get(
        PayrollRunTask, (part_time_run.id, task.id)
    ) is not None
    assert not (
        await db_session.get(PayrollRunTask, (full_time_run.id, task.id))
    )
    assert await db_session.scalar(
        select(func.count()).select_from(PayrollRun).where(
            PayrollRun.payroll_period_id == period.id
        )
    ) == 2


@pytest.mark.asyncio
async def test_lock_rolls_back_period_and_run_when_recompute_fails(
    db_session, authenticated_user, record_id_factory, monkeypatch
):
    """A failure after run insertion leaves the period open with no partial run."""
    employee = make_user(record_id_factory, "Payroll Employee")
    period = make_period(record_id_factory, "OPEN")
    db_session.add_all([employee, period])
    await db_session.flush()
    period_id = period.id
    await db_session.commit()

    async def fail_recompute(*_args, **_kwargs):
        raise RuntimeError("simulated calculation failure")

    monkeypatch.setattr(
        PayrollCoreService, "_recompute", staticmethod(fail_recompute)
    )
    with pytest.raises(RuntimeError, match="simulated calculation failure"):
            await PayrollCoreService.lock_period(
                db_session, period_id, authenticated_user.id
            )

    persisted_period = await db_session.get(PayrollPeriod, period_id)
    assert persisted_period.status == "OPEN"
    assert await db_session.scalar(
        select(func.count()).select_from(PayrollRun).where(
            PayrollRun.payroll_period_id == period_id
        )
    ) == 0


@pytest.mark.asyncio
async def test_approved_payslip_keeps_rate_snapshot_and_rejects_run_changes(
    db_session, authenticated_user, record_id_factory
):
    """Changing an employee's live rate does not alter an approved payslip."""
    employee = make_user(record_id_factory, "Payroll Employee")
    period = make_period(record_id_factory, "IN_REVIEW")
    run = PayrollRun(
        id=record_id_factory("run"),
        payroll_period_id=period.id,
        employee_id=employee.id,
        is_monthly=True, is_task_based=False,
        base_rate_snapshot=Decimal("30000.00"),
        rate_divisor_snapshot=313,
        hours_per_day_snapshot=Decimal("8.00"),
        status="DRAFT",
        dtr_status="APPROVED",
    )
    db_session.add_all([employee, period, run])
    await db_session.flush()

    payslip = await PayrollCoreService.approve_run(
        db_session, run.id, authenticated_user.id
    )
    original_net = payslip.net_pay
    employee.base_rate = Decimal("50000.00")
    await db_session.commit()

    stored_payslip = await db_session.get(Payslip, payslip.id)
    _, _, _, _, _, _, recomputed = await PayrollCoreService.get_run(
        db_session, run.id
    )
    assert stored_payslip.snapshot["base_rate"] == "30000.00"
    assert stored_payslip.net_pay == original_net
    assert recomputed.net_pay == original_net
    with pytest.raises(ConflictError, match="immutable"):
        await PayrollCoreService.add_override(
            db_session,
            run.id,
            authenticated_user.id,
            {
                "line_type": "earning",
                "description": "Late bonus",
                "amount": Decimal("100.00"),
                "reason": "Approved correction",
            },
        )


@pytest.mark.asyncio
async def test_task_pay_reference_cannot_be_snapshotted_twice(
    db_session, authenticated_user, record_id_factory
):
    """A task line's unique reference prevents payment on two payslips."""
    employee_a = make_user(record_id_factory, "Employee A")
    employee_b = make_user(record_id_factory, "Employee B")
    period = make_period(record_id_factory, "IN_REVIEW")
    runs = [
        PayrollRun(
            id=record_id_factory("run"),
            payroll_period_id=period.id,
            employee_id=employee.id,
            is_monthly=True, is_task_based=False,
            base_rate_snapshot=Decimal("30000.00"),
            rate_divisor_snapshot=313,
            hours_per_day_snapshot=Decimal("8.00"),
            status="APPROVED",
            dtr_status="APPROVED",
        )
        for employee in (employee_a, employee_b)
    ]
    slips = [
        Payslip(
            id=record_id_factory("slip"),
            payroll_run_id=run.id,
            employee_id=run.employee_id,
            payroll_period_id=period.id,
            snapshot={},
            gross_pay=Decimal("100.00"),
            total_deductions=Decimal("0.00"),
            net_pay=Decimal("100.00"),
        )
        for run in runs
    ]
    db_session.add_all([employee_a, employee_b, period, *runs, *slips])
    await db_session.flush()
    db_session.add(
        PayslipLine(
            id=record_id_factory("line"),
            payslip_id=slips[0].id,
            line_type="earning",
            source="task",
            description="Deliverable",
            amount=Decimal("100.00"),
            reference_type="task",
            reference_id="same-task",
        )
    )
    await db_session.flush()
    db_session.add(
        PayslipLine(
            id=record_id_factory("line"),
            payslip_id=slips[1].id,
            line_type="earning",
            source="task",
            description="Deliverable",
            amount=Decimal("100.00"),
            reference_type="task",
            reference_id="same-task",
        )
    )

    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()

@pytest.mark.asyncio
async def test_rerun_period_sweeps_new_tasks_and_recomputes_draft_runs(
    db_session, authenticated_user, record_id_factory
):
    """A rerun attaches newly approved tasks, creates runs for new payees,
    recomputes draft runs, and leaves approved runs untouched."""
    employee = make_user(record_id_factory, "Monthly Employee")
    late_task_payee = User(
        id=record_id_factory("user"),
        username=record_id_factory("login"),
        email=f"{record_id_factory('mail')}@example.test",
        full_name="Late Task Payee",
        hashed_password="unused",
        is_active=True,
        is_monthly=False, is_task_based=True,
    )
    period = make_period(record_id_factory, "OPEN")
    first_task = Task(
        id=record_id_factory("task"),
        title="First approved deliverable",
        status="approved",
        pay_amount=Decimal("250.00"),
        approved_by=authenticated_user.id,
        approved_at=datetime(2026, 3, 10, 12, tzinfo=timezone.utc),
    )
    first_assignment = TaskAssignment(
        id=record_id_factory("assignment"),
        task_id=first_task.id,
        user_id=late_task_payee.id,
        assigned_by=authenticated_user.id,
        assigned_at=datetime(2026, 3, 1),
        is_active=True,
        status="active",
    )
    db_session.add_all([employee, late_task_payee, period, first_task, first_assignment])
    await db_session.flush()
    await PayrollCoreService.lock_period(db_session, period.id, authenticated_user.id)

    monthly_run = await db_session.scalar(
        select(PayrollRun).where(
            PayrollRun.payroll_period_id == period.id,
            PayrollRun.employee_id == employee.id,
        )
    )
    assert monthly_run is not None
    # No new tasks yet: rerun sweeps nothing but still recomputes drafts.
    stats = await PayrollCoreService.rerun_period(db_session, period.id, authenticated_user.id)
    assert stats["new_tasks"] == 0
    assert stats["new_runs"] == 0
    assert stats["recomputed_runs"] >= 1

    # A task approved after the lock is swept in on the next rerun.
    late_task = Task(
        id=record_id_factory("task"),
        title="Late approved deliverable",
        status="approved",
        pay_amount=Decimal("180.00"),
        approved_by=authenticated_user.id,
        approved_at=datetime(2026, 3, 12, 12, tzinfo=timezone.utc),
    )
    late_assignment = TaskAssignment(
        id=record_id_factory("assignment"),
        task_id=late_task.id,
        user_id=late_task_payee.id,
        assigned_by=authenticated_user.id,
        assigned_at=datetime(2026, 3, 1),
        is_active=True,
        status="active",
    )
    db_session.add_all([late_task, late_assignment])
    await db_session.flush()

    stats = await PayrollCoreService.rerun_period(db_session, period.id, authenticated_user.id)
    assert stats["new_tasks"] == 1
    assert stats["new_runs"] == 0
    payee_run = await db_session.scalar(
        select(PayrollRun).where(
            PayrollRun.payroll_period_id == period.id,
            PayrollRun.employee_id == late_task_payee.id,
        )
    )
    assert payee_run is not None
    assert await db_session.get(PayrollRunTask, (payee_run.id, late_task.id)) is not None

    # Approved runs are not recomputed and approved periods reject reruns.
    monthly_run.status = "APPROVED"
    await db_session.flush()
    stats = await PayrollCoreService.rerun_period(db_session, period.id, authenticated_user.id)
    recomputed_ids = stats["recomputed_runs"]
    total_draft_runs = await db_session.scalar(
        select(func.count()).select_from(PayrollRun).where(
            PayrollRun.payroll_period_id == period.id,
            PayrollRun.status != "APPROVED",
        )
    )
    assert recomputed_ids == total_draft_runs

    period_row = await db_session.get(PayrollPeriod, period.id)
    period_row.status = "APPROVED"
    await db_session.flush()
    with pytest.raises(ConflictError):
        await PayrollCoreService.rerun_period(db_session, period.id, authenticated_user.id)



def test_payroll_run_roles_allow_viewers_but_limit_mutations():
    """Finance can view runs; HR can manage them; employees cannot."""
    finance = SimpleNamespace(roles=["finance"], is_superuser=False)
    hr = SimpleNamespace(roles=["hr"], is_superuser=False)
    employee = SimpleNamespace(roles=["employee"], is_superuser=False)

    _viewer(finance)
    _hr(hr)
    with pytest.raises(ForbiddenError):
        _hr(finance)
    with pytest.raises(ForbiddenError):
        _viewer(employee)


@pytest.mark.asyncio
async def test_payroll_run_api_enforces_hr_and_finance_permissions(
    authenticated_client, authenticated_user, db_session
):
    """The API permits finance reads but restricts payroll mutations to HR."""
    authenticated_user.is_superuser = False
    authenticated_user.roles[0].code = "employee"
    await db_session.flush()
    employee_read = await authenticated_client.get(
        "/api/payroll/runs/missing-run"
    )
    assert employee_read.status_code == 403

    authenticated_user.roles[0].code = "finance"
    await db_session.flush()
    finance_read = await authenticated_client.get(
        "/api/payroll/runs/missing-run"
    )
    finance_write = await authenticated_client.post(
        "/api/payroll/runs/missing-run/approve"
    )
    assert finance_read.status_code == 404
    assert finance_write.status_code == 403

    authenticated_user.roles[0].code = "hr"
    await db_session.flush()
    hr_write = await authenticated_client.post(
        "/api/payroll/runs/missing-run/approve"
    )
    assert hr_write.status_code == 404






@pytest.mark.asyncio
async def test_employee_payslip_list_is_scoped_to_authenticated_employee(
    authenticated_client, authenticated_user, db_session, record_id_factory
):
    other_employee = make_user(record_id_factory, "Other Employee")
    period = make_period(record_id_factory, "PAID")
    employees = [authenticated_user, other_employee]
    runs = [
        PayrollRun(
            id=record_id_factory("run"),
            payroll_period_id=period.id,
            employee_id=employee.id,
            is_monthly=True, is_task_based=False,
            base_rate_snapshot=Decimal("30000.00"),
            rate_divisor_snapshot=313,
            hours_per_day_snapshot=Decimal("8.00"),
            status="APPROVED",
            dtr_status="APPROVED",
        )
        for employee in employees
    ]
    slips = [
        Payslip(
            id=record_id_factory("slip"),
            payroll_run_id=run.id,
            employee_id=run.employee_id,
            payroll_period_id=period.id,
            snapshot={"base_rate": "30000.00"},
            gross_pay=Decimal("100.00"),
            total_deductions=Decimal("0.00"),
            net_pay=Decimal("100.00"),
        )
        for run in runs
    ]
    db_session.add_all([other_employee, period, *runs, *slips])
    await db_session.flush()
    db_session.add(
        PayslipLine(
            id=record_id_factory("line"),
            payslip_id=slips[0].id,
            line_type="earning",
            source="base",
            description="Semi-monthly base",
            amount=Decimal("100.00"),
        )
    )
    await db_session.flush()

    response = await authenticated_client.get("/api/payroll/my-payslips")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["data"][0]["employee_id"] == authenticated_user.id
    assert payload["data"][0]["period_status"] == "PAID"
    assert payload["data"][0]["line_items"][0]["description"] == "Semi-monthly base"

    unpaid_period = make_period(record_id_factory, "APPROVED")
    unpaid_period.start_date = date(2026, 4, 1)
    unpaid_period.end_date = date(2026, 4, 15)
    unpaid_period.cutoff = date(2026, 4, 15)
    unpaid_run = PayrollRun(
        id=record_id_factory("run"),
        payroll_period_id=unpaid_period.id,
        employee_id=authenticated_user.id,
        is_monthly=True, is_task_based=False,
        base_rate_snapshot=Decimal("30000.00"),
        rate_divisor_snapshot=313,
        hours_per_day_snapshot=Decimal("8.00"),
        status="APPROVED",
        dtr_status="APPROVED",
    )
    unpaid_slip = Payslip(
        id=record_id_factory("slip"),
        payroll_run_id=unpaid_run.id,
        employee_id=authenticated_user.id,
        payroll_period_id=unpaid_period.id,
        snapshot={"base_rate": "30000.00"},
        gross_pay=Decimal("100.00"),
        total_deductions=Decimal("0.00"),
        net_pay=Decimal("100.00"),
    )
    db_session.add_all([unpaid_period, unpaid_run, unpaid_slip])
    await db_session.flush()

    response = await authenticated_client.get("/api/payroll/my-payslips")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert all(item["period_status"] == "PAID" for item in payload["data"])


@pytest.mark.asyncio
async def test_legacy_entry_routes_are_removed(authenticated_client):
    """The retired payroll entry routes and generic payroll entity routes no longer exist."""
    assert (await authenticated_client.post("/api/payroll/entries/missing-entry/approve")).status_code == 404
    assert (await authenticated_client.get("/api/payroll/periods/missing-period/preview")).status_code == 404
    for entity in ("payroll_entry", "payroll_line_item", "invoice"):
        assert (await authenticated_client.post(f"/api/entity/{entity}", json={"data": {}})).status_code == 404
