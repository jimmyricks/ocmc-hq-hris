from decimal import Decimal

import pytest
from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.seeds import run_all_seeds
from app.modules.payroll.models import UserTaskRate
from app.modules.project_tasks.models import TaskType


@pytest.mark.asyncio
async def test_pay_profile_update_returns_pay_fields_without_credentials(
    authenticated_client, authenticated_user, db_session, record_id_factory
):
    await run_all_seeds(db_session)
    authenticated_user.roles = [await db_session.scalar(select(Role).where(Role.code == "hr"))]
    authenticated_user.is_superuser = False
    employee = User(
        id=record_id_factory("user"),
        username=record_id_factory("pay-profile"),
        email=f"{record_id_factory('pay-profile')}@example.test",
        full_name="Pay Profile Employee",
        hashed_password="stored-hash-value",
        is_active=True,
        is_task_based=True,
    )
    db_session.add(employee)
    await db_session.commit()

    response = await authenticated_client.put(
        f"/api/payroll/employees/{employee.id}/profile",
        json={
            "is_monthly": True,
            "is_task_based": True,
            "base_rate": "25000.00",
            "rate_divisor": 313,
            "hours_per_day": "8",
        },
    )

    assert response.status_code == 200, response.text
    assert "hashed_password" not in response.json()["data"]


@pytest.mark.asyncio
async def test_payroll_setup_status_counts_employee_pay_gaps(
    authenticated_client, authenticated_user, db_session, record_id_factory
):
    authenticated_user.is_monthly = True
    authenticated_user.base_rate = Decimal("30000")

    def employee(label: str, **overrides) -> User:
        values = {
            "id": record_id_factory("user"),
            "username": record_id_factory(label),
            "email": f"{record_id_factory(label)}@example.test",
            "full_name": label.replace("-", " ").title(),
            "hashed_password": "stored-hash-value",
            "is_active": True,
        }
        values.update(overrides)
        return User(**values)

    missing_type = employee("missing-type")
    monthly_missing_base = employee("monthly-missing-base", is_monthly=True)
    monthly_ready = employee(
        "monthly-ready", is_monthly=True, base_rate=Decimal("25000")
    )
    task_missing_rate = employee("task-missing-rate", is_task_based=True)
    task_unassigned_rate = employee("task-unassigned-rate", is_task_based=True)
    task_ready = employee("task-ready", is_task_based=True)
    task_superseded_rate = employee("task-superseded-rate", is_task_based=True)
    inactive_missing = employee("inactive-missing", is_active=False)
    task_type = TaskType(
        id=record_id_factory("task-type"),
        name="Video edit",
        unit="deliverable",
        requires_approval=True,
        submission_mode="link",
    )
    superseded_task_type = TaskType(
        id=record_id_factory("task-type"),
        name="Legacy video edit",
        unit="deliverable",
        requires_approval=True,
        submission_mode="link",
        superseded_by=task_type.id,
    )
    db_session.add_all(
        [
            missing_type,
            monthly_missing_base,
            monthly_ready,
            task_missing_rate,
            task_unassigned_rate,
            task_ready,
            task_superseded_rate,
            inactive_missing,
            task_type,
            superseded_task_type,
        ]
    )
    await db_session.flush()
    db_session.add_all(
        [
            UserTaskRate(
                id=record_id_factory("rate"),
                task_type_id=task_type.id,
                user_id=task_unassigned_rate.id,
                rate=Decimal("100"),
                is_assigned=False,
            ),
            UserTaskRate(
                id=record_id_factory("rate"),
                task_type_id=task_type.id,
                user_id=task_ready.id,
                rate=Decimal("100"),
                is_assigned=True,
            ),
            UserTaskRate(
                id=record_id_factory("rate"),
                task_type_id=superseded_task_type.id,
                user_id=task_superseded_rate.id,
                rate=Decimal("100"),
                is_assigned=True,
            ),
        ]
    )
    await db_session.commit()

    response = await authenticated_client.get("/api/payroll/setup-status")

    assert response.status_code == 200, response.text
    assert response.json()["data"] == {
        "active_employee_count": 8,
        "task_type_count": 1,
        "missing_pay_type_count": 1,
        "missing_monthly_base_rate_count": 1,
        "missing_task_rate_count": 3,
    }


@pytest.mark.asyncio
async def test_payroll_setup_status_requires_pay_profile_manager(
    authenticated_client, authenticated_user
):
    authenticated_user.is_superuser = False
    authenticated_user.roles[0].code = "employee"

    response = await authenticated_client.get("/api/payroll/setup-status")

    assert response.status_code == 403
