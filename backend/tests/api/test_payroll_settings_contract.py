"""Contract tests for explicit payroll settings and period paging (Phase 2, payroll)."""

from __future__ import annotations

from uuid import uuid4

import pytest

from app.core.framework.models.auth import User
from app.core.security import open_session
from tests.api.test_project_task_api_20260723 import _create_tables  # noqa: F401


@pytest.mark.asyncio
async def test_settings_can_be_read_and_updated(superuser_client):
    updated = await superuser_client.put("/api/payroll/settings", json={"currency": "USD", "grace_minutes": 5})
    read = await superuser_client.get("/api/payroll/settings")

    assert updated.status_code == 200
    assert updated.json()["data"]["currency"] == "USD"
    assert read.json()["data"]["grace_minutes"] == 5


@pytest.mark.asyncio
async def test_settings_update_rejects_unknown_fields(superuser_client):
    response = await superuser_client.put("/api/payroll/settings", json={"id": "forged-id"})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_settings_update_is_refused_without_permission(db_session, client):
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

    response = await client.put(
        "/api/payroll/settings",
        json={"currency": "EUR"},
        headers={"Authorization": f"Bearer {tokens.access_token}"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_periods_page_reports_total_and_page(superuser_client):
    response = await superuser_client.get("/api/payroll/periods", params={"page": 1, "page_size": 2})

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["page"] == 1 and payload["page_size"] == 2
    assert payload["total"] >= 0
