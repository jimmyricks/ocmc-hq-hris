import pytest
from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.seeds import run_all_seeds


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
