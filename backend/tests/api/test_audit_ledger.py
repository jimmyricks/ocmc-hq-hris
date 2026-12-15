"""Contract tests for the audit log, workflow ledger, and error log endpoints."""

from __future__ import annotations

import json
from datetime import datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.framework.models.infrastructure import ErrorLog, WorkflowLedger
from app.modules.collaboration_audit.models.oc_audit_log import OcAuditLog

pytestmark = pytest.mark.asyncio


async def _seed_audit_log(db: AsyncSession) -> OcAuditLog:
    record = OcAuditLog(
        id="AUD-TEST1",
        reference_entity="task",
        reference_id="TASK-1",
        action="update",
        old_values=json.dumps({"title": "Old"}),
        new_values=json.dumps({"title": "New"}),
        actor_id=None,
        ip_address="127.0.0.1",
        timestamp=datetime.utcnow(),
    )
    db.add(record)
    await db.commit()
    return record


async def test_audit_log_list_is_light_and_detail_returns_snapshots(
    superuser_client, db_session
):
    record = await _seed_audit_log(db_session)

    listed = await superuser_client.get("/api/audit-ledger/audit-logs")
    assert listed.status_code == 200, listed.text
    items = listed.json()["data"]["items"]
    row = next(item for item in items if item["id"] == record.id)
    assert row["action"] == "update"
    assert row["old_values"] is None
    assert row["new_values"] is None

    detail = await superuser_client.get(f"/api/audit-ledger/audit-logs/{record.id}")
    assert detail.status_code == 200, detail.text
    data = detail.json()["data"]
    assert data["old_values"] == {"title": "Old"}
    assert data["new_values"] == {"title": "New"}
    assert data["ip_address"] == "127.0.0.1"


async def test_workflow_ledger_lists_state_transitions(superuser_client, db_session):
    db_session.add(
        WorkflowLedger(
            id="wl-1",
            entity_type="task",
            record_id="TASK-9",
            previous_state="to_do",
            next_state="in_progress",
            action="start",
            changed_by=None,
            changed_at=datetime.utcnow(),
            notes="picked up",
        )
    )
    await db_session.commit()

    listed = await superuser_client.get(
        "/api/audit-ledger/workflow-ledger", params={"entity_type": "task"}
    )
    assert listed.status_code == 200, listed.text
    items = listed.json()["data"]["items"]
    row = next(item for item in items if item["record_id"] == "TASK-9")
    assert row["previous_state"] == "to_do"
    assert row["next_state"] == "in_progress"
    assert row["changed_by_name"] == "System"
    assert row["notes"] == "picked up"


async def test_error_logs_truncate_list_message_and_detail_returns_full(
    superuser_client, db_session
):
    long_message = "boom " * 200
    db_session.add(
        ErrorLog(id="ERR-TEST1", status=500, title="Boom", message=long_message)
    )
    await db_session.commit()

    listed = await superuser_client.get("/api/audit-ledger/error-logs")
    assert listed.status_code == 200, listed.text
    items = listed.json()["data"]["items"]
    row = next(item for item in items if item["id"] == "ERR-TEST1")
    assert len(row["message"]) <= 501
    assert row["message"].endswith("…")

    detail = await superuser_client.get("/api/audit-ledger/error-logs/ERR-TEST1")
    assert detail.status_code == 200, detail.text
    assert detail.json()["data"]["message"] == long_message


async def test_expected_client_errors_are_not_persisted_as_error_logs(
    superuser_client
):
    """401/403/409 client outcomes must not flood core_error_log."""
    before = (
        await superuser_client.get("/api/audit-ledger/error-logs", params={"page_size": 1})
    ).json()["data"]["total"]

    # Drop the admin JWT so the request is unauthenticated -> 401.
    auth = superuser_client.headers.pop("Authorization", None)
    assert (await superuser_client.get("/api/admin/users")).status_code in (401, 403)
    if auth:
        superuser_client.headers["Authorization"] = auth

    after = (
        await superuser_client.get("/api/audit-ledger/error-logs", params={"page_size": 1})
    ).json()["data"]["total"]
    assert after == before


async def test_audit_endpoints_require_auth(client):
    for path in (
        "/api/audit-ledger/audit-logs",
        "/api/audit-ledger/workflow-ledger",
        "/api/audit-ledger/error-logs",
    ):
        response = await client.get(path)
        assert response.status_code in (401, 403), (path, response.status_code)
