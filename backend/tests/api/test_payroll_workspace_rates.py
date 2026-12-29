from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest
from sqlalchemy import func, select

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError
from app.core.framework.models.auth import User
from app.core.framework.models.infrastructure import WorkflowLedger
from app.application.services.access_control.row_scope_service import RowScopeService
from app.api.app.payroll import _require_payroll_admin
from app.modules.collaboration_audit.models import Ledger
from app.modules.payroll.models import (
    PayrollPeriod,
    UserTaskRate,
)
from app.modules.payroll.services import PayrollService
from app.modules.payroll.jobs import payroll_periods_due_for_creation
from app.modules.project_tasks.models import (
    Project,
    Task,
    TaskAssignment,
    TaskSubmission,
    TaskType,
)
from app.modules.project_tasks.services import TaskApprovalService
from app.modules.workspaces.models import Workspace, WorkspaceMembership
from app.modules.workspaces.services import WorkspaceService


@pytest.mark.parametrize(
    ("year", "month", "last_day"),
    [(2026, 2, 28), (2028, 2, 29), (2026, 4, 30), (2026, 10, 31)],
)
def test_bi_monthly_periods_cover_both_halves_of_calendar_month(year, month, last_day):
    first, second = PayrollService.bi_monthly_periods(year, month)
    assert first["start_date"] == date(year, month, 1)
    assert first["end_date"] == first["cutoff"] == date(year, month, 14)
    assert first["pay_date"] == date(year, month, 15)
    assert second["start_date"] == date(year, month, 15)
    assert second["end_date"] == second["cutoff"] == second["pay_date"] == date(year, month, last_day)




@pytest.mark.asyncio
async def test_legacy_preview_is_retired_and_canonical_lock_rejects_empty_period(
    db_session, authenticated_user, record_id_factory
):
    period = PayrollPeriod(
        id=record_id_factory("period"),
        label="Empty period",
        period_type="bi_monthly",
        start_date=date(2026, 10, 1),
        end_date=date(2026, 10, 15),
        cutoff=date(2026, 10, 15),
        status="OPEN",
    )
    db_session.add(period)
    await db_session.flush()
    period_id = period.id
    await db_session.commit()

    with pytest.raises(ConflictError, match="There is no payroll to generate"):
        await PayrollService.generate_payroll(db_session, authenticated_user, period_id)
    assert (await db_session.get(PayrollPeriod, period_id)).status == "OPEN"


@pytest.mark.asyncio
async def test_period_creation_enforces_canonical_ranges_and_rejects_overlap(
    db_session, authenticated_user
):
    with pytest.raises(BadRequestError, match="days 1–14"):
        await PayrollService.create_payroll_period(
            db_session,
            authenticated_user,
            {
                "start_date": date(2026, 10, 1),
                "end_date": date(2026, 10, 15),
            },
        )

    data = {
        "period_type": "bi_monthly",
        "start_date": date(2026, 10, 1),
        "end_date": date(2026, 10, 14),
        "cutoff": date(2026, 10, 14),
    }
    first = await PayrollService.create_payroll_period(
        db_session, authenticated_user, data
    )
    assert first.id
    with pytest.raises(ConflictError, match="already covers"):
        await PayrollService.create_payroll_period(
            db_session, authenticated_user, data
        )


class RateQuery:
    def __init__(self, value, missing=False):
        self.value = value
        self.missing = missing

    async def scalar(self, _query):
        if self.missing:
            return None
        return SimpleNamespace(rate=self.value)


@pytest.mark.asyncio
async def test_employee_rate_overrides_default_and_default_is_fallback():
    task_type = SimpleNamespace(id="type-x", unit="per_task", default_rate=Decimal("100.00"))
    assert await PayrollService.resolve_rate(
        RateQuery(Decimal("125.50")), task_type, "employee-a"
    ) == Decimal("125.50")
    assert await PayrollService.resolve_rate(
        RateQuery(None), task_type, "employee-b"
    ) == Decimal("100.00")

    without_default = SimpleNamespace(id="type-y", unit="per_task", default_rate=None)
    with pytest.raises(BadRequestError, match="base rate or employee override"):
        await PayrollService.resolve_rate(RateQuery(None), without_default, "employee-c")
    with pytest.raises(BadRequestError, match="Set up this employee"):
        await PayrollService.resolve_rate(RateQuery(None, missing=True), task_type, "employee-d")


def test_payroll_snapshot_uses_decimal_rounding_and_one_deliverable():
    assert PayrollService.resolve_snapshot(Decimal("125.505")) == (
        Decimal("125.51"),
        Decimal("1.00"),
        Decimal("125.51"),
    )
    with pytest.raises(BadRequestError, match="one approved deliverable"):
        PayrollService.resolve_snapshot(Decimal("50"), Decimal("2"))


def test_payroll_requires_hr_or_system_admin_for_employee_rates():
    _require_payroll_admin(
        SimpleNamespace(roles=["hr"], is_superuser=False)
    )
    _require_payroll_admin(
        SimpleNamespace(roles=[], is_superuser=True)
    )
    with pytest.raises(ForbiddenError):
        _require_payroll_admin(
            SimpleNamespace(roles=["project_manager"], is_superuser=False)
        )






@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("task_type", "rate", "message"),
    [
        (None, Decimal("125"), "Task type is required"),
        (SimpleNamespace(id="x", unit="per_task", default_rate=None), None, "base rate or employee override"),
        (SimpleNamespace(id="x", unit="per_task", default_rate=None), Decimal("0"), "positive"),
        (SimpleNamespace(id="x", unit="per_hour", default_rate=Decimal("125")), Decimal("125"), "captured hours"),
    ],
)
async def test_payroll_rejects_missing_or_invalid_employee_rates(task_type, rate, message):
    with pytest.raises(BadRequestError, match=message):
        await PayrollService.resolve_rate(RateQuery(rate), task_type, "user")




@pytest.mark.parametrize(
    ("run_date", "expected_ranges"),
    [
        (date(2026, 10, 14), [(date(2026, 10, 1), date(2026, 10, 14))]),
        (date(2026, 10, 15), []),
        (date(2026, 10, 31), [(date(2026, 10, 15), date(2026, 10, 31))]),
        (date(2026, 2, 14), [(date(2026, 2, 1), date(2026, 2, 14))]),
        (date(2026, 2, 28), [(date(2026, 2, 15), date(2026, 2, 28))]),
    ],
)
def test_scheduled_payroll_periods_follow_configured_creation_dates(
    run_date, expected_ranges
):
    periods = payroll_periods_due_for_creation(run_date)
    assert [(item["start_date"], item["end_date"]) for item in periods] == expected_ranges




@pytest.mark.asyncio
async def test_employee_rate_api_validates_workspace_type_and_membership(
    authenticated_client, db_session, authenticated_user, record_id_factory
):
    workspace = Workspace(
        id=record_id_factory("workspace"),
        name="Rate API Workspace",
        slug=record_id_factory("rate-api"),
        color="#336699",
        timezone="UTC",
        is_active=True,
    )
    other_workspace = Workspace(
        id=record_id_factory("workspace"),
        name="Other Workspace",
        slug=record_id_factory("other"),
        color="#663399",
        timezone="UTC",
        is_active=True,
    )
    task_type = TaskType(
        id=record_id_factory("type"),
        name="API Type",
        unit="per_task",
        default_rate=Decimal("100.00"),
    )
    db_session.add_all([workspace, other_workspace])
    await db_session.flush()
    db_session.add_all(
        [
            task_type,
            WorkspaceMembership(
                id=record_id_factory("membership"),
                workspace_id=workspace.id,
                user_id=authenticated_user.id,
                membership_role="member",
                is_home=True,
                is_active=True,
            ),
        ]
    )
    await db_session.flush()

    response = await authenticated_client.post(
        "/api/payroll/rates",
        json={
            "task_type_id": task_type.id,
            "user_id": authenticated_user.id,
            "rate": "125.50",
        },
    )
    assert response.status_code == 200, response.text
    rate_id = response.json()["data"]["id"]
    assert response.json()["data"]["rate"] == 125.5

    breakdown = await authenticated_client.get(
        f"/api/payroll/hr/users/{authenticated_user.id}/rates"
    )
    assert breakdown.status_code == 200, breakdown.text
    assert breakdown.json()["data"]["rates"][0]["applied_rate"] == 125.5

    inherited = await authenticated_client.put(
        f"/api/payroll/rates/{rate_id}",
        json={
            "task_type_id": task_type.id,
            "user_id": authenticated_user.id,
            "rate": None,
        },
    )
    assert inherited.status_code == 200, inherited.text
    assert inherited.json()["data"]["rate"] is None
    breakdown = await authenticated_client.get(
        f"/api/payroll/hr/users/{authenticated_user.id}/rates"
    )
    assert breakdown.json()["data"]["rates"][0]["override_rate"] is None
    assert breakdown.json()["data"]["rates"][0]["applied_rate"] == 100
    summary = await authenticated_client.get("/api/payroll/hr/summary")
    assert summary.status_code == 200, summary.text

    duplicate = await authenticated_client.post(
        "/api/payroll/rates",
        json={
            "task_type_id": task_type.id,
            "user_id": authenticated_user.id,
            "rate": "130.00",
        },
    )
    assert duplicate.status_code == 409







