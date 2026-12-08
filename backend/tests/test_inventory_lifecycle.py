from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy import select
from tests.conftest import TEST_DATABASE_URL, truncate_all
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base
from app.core.framework.models.auth import User
from app.core.security import CurrentUser
from app.modules.inventory.models import InventoryItem, ItemGroup, StockMovement
from app.modules.workspaces.models import Workspace, WorkspaceMembership
from app.modules.inventory.services import (
    get_request,
    list_items,
    list_reorder_alerts,
    list_requests,
    record_opening_balance,
    receipt_action,
    request_action,
    save_receipt,
    save_request,
)
from app.modules.inventory.workflows import seed_inventory_workflows


@pytest.mark.asyncio
async def test_purchase_receipts_only_add_confirmed_partial_quantities():
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as connection:
        await truncate_all(connection)
    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    requester_id = str(uuid4())
    admin_id = str(uuid4())
    requester = CurrentUser(id=requester_id, username="requester", roles=["employee"])
    admin = CurrentUser(id=admin_id, username="admin", roles=["administrator"])

    async with session_maker() as db:
        workspace = Workspace(
            id=str(uuid4()), name="Test Workspace", slug="test-workspace",
            color="#123456", timezone="UTC", is_active=True,
        )
        db.add_all([
            User(id=requester_id, username="requester", email="requester@example.test", full_name="Requester", hashed_password="x"),
            User(id=admin_id, username="admin", email="admin@example.test", full_name="Admin", hashed_password="x", is_superuser=True),
            workspace,
        ])
        await db.flush()
        db.add(WorkspaceMembership(
            id=str(uuid4()), workspace_id=workspace.id, user_id=requester_id,
            membership_role="supervisor", is_home=True, is_active=True,
        ))
        group = ItemGroup(id=str(uuid4()), name="Office supplies")
        item = InventoryItem(
            id=str(uuid4()),
            code="PAPER-A4",
            name="A4 Paper",
            group_id=group.id,
            unit="ream",
            reorder_level=5,
            opening_balance_recorded=False,
        )
        db.add(group)
        await db.flush()
        db.add(item)
        await db.commit()
        await seed_inventory_workflows(db)

        await record_opening_balance(db, admin, item.id, 4, "Initial count")
        assert len(await list_reorder_alerts(db, admin)) == 1
        request = await save_request(db, requester, {
            "notes": "Restock",
            "lines": [{"item_id": item.id, "quantity": 10}],
        })
        assert (await list_items(db, admin))[0]["on_hand"] == 4
        await request_action(db, requester, request["id"], "submit_for_approval")
        await request_action(db, admin, request["id"], "approve")

        request = await get_request(db, requester, request["id"])
        request_line_id = request["lines"][0]["id"]
        first = await save_receipt(db, admin, {
            "request_id": request["id"],
            "lines": [{"request_line_id": request_line_id, "quantity": 3}],
        })
        assert (await list_items(db, admin))[0]["on_hand"] == 4
        await receipt_action(db, admin, first["id"], "submit_receipt")
        await receipt_action(db, admin, first["id"], "confirm_receipt")
        assert (await list_items(db, admin))[0]["on_hand"] == 7
        assert await list_reorder_alerts(db, admin) == []
        with pytest.raises(PermissionError):
            await receipt_action(db, admin, first["id"], "confirm_receipt")
        assert (await list_items(db, admin))[0]["on_hand"] == 7

        request = await get_request(db, requester, request["id"])
        assert request["progress"] == "partially_received"
        second = await save_receipt(db, admin, {
            "request_id": request["id"],
            "lines": [{"request_line_id": request_line_id, "quantity": 7}],
        })
        await receipt_action(db, admin, second["id"], "submit_receipt")
        await receipt_action(db, admin, second["id"], "confirm_receipt")
        assert (await list_items(db, admin))[0]["on_hand"] == 14
        assert (await get_request(db, requester, request["id"]))["progress"] == "fully_received"
        movements = (await db.scalars(
            select(StockMovement).where(StockMovement.item_id == item.id)
        )).all()
        assert len(movements) == 3
        assert sum(movement.quantity_delta for movement in movements) == 14

    await engine.dispose()


@pytest.mark.asyncio
async def test_request_visibility_opening_balance_once_and_over_receipt_guard():
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as connection:
        await truncate_all(connection)
    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    user_id, other_id, admin_id = str(uuid4()), str(uuid4()), str(uuid4())
    user = CurrentUser(id=user_id, username="owner", roles=["employee"])
    other = CurrentUser(id=other_id, username="other", roles=["employee"])
    admin = CurrentUser(id=admin_id, username="admin", roles=["administrator"])

    async with session_maker() as db:
        workspace = Workspace(
            id=str(uuid4()), name="Test Workspace", slug="test-workspace",
            color="#123456", timezone="UTC", is_active=True,
        )
        db.add_all([
            User(id=user_id, username="owner", email="owner@example.test", full_name="Owner", hashed_password="x"),
            User(id=other_id, username="other", email="other@example.test", full_name="Other", hashed_password="x"),
            User(id=admin_id, username="admin", email="admin@example.test", full_name="Admin", hashed_password="x", is_superuser=True),
            workspace,
        ])
        await db.flush()
        db.add(WorkspaceMembership(
            id=str(uuid4()), workspace_id=workspace.id, user_id=user_id,
            membership_role="supervisor", is_home=True, is_active=True,
        ))
        group = ItemGroup(id=str(uuid4()), name="Equipment")
        item = InventoryItem(
            id=str(uuid4()), code="MON-1", name="Monitor", group_id=group.id,
            unit="each", opening_balance_recorded=False,
        )
        db.add(group)
        await db.flush()
        db.add(item)
        await db.commit()
        await seed_inventory_workflows(db)
        assert await list_items(db, user) == [
            {
                "id": item.id,
                "code": item.code,
                "name": item.name,
                "group_id": group.id,
                "group_name": group.name,
                "unit": item.unit,
                "on_hand": 0,
                "reorder_level": 0,
                "reorder_alert": False,
                "is_active": True,
                "opening_balance_recorded": False,
            }
        ]
        with pytest.raises(PermissionError, match="workspace supervisors"):
            await list_items(db, other)
        with pytest.raises(PermissionError):
            await record_opening_balance(db, user, item.id, 1, "Not permitted")
        await record_opening_balance(db, admin, item.id, 0, "Counted empty")
        with pytest.raises(ValueError, match="already been recorded"):
            await record_opening_balance(db, admin, item.id, 1, "Duplicate")

        request = await save_request(db, user, {"lines": [{"item_id": item.id, "quantity": 2}]})
        assert len(await list_requests(db, user)) == 1
        with pytest.raises(PermissionError):
            await list_requests(db, other)
        await request_action(db, user, request["id"], "submit_for_approval")
        await request_action(db, admin, request["id"], "approve")
        request = await get_request(db, user, request["id"])
        with pytest.raises(ValueError, match="exceeds the remaining"):
            await save_receipt(db, admin, {
                "request_id": request["id"],
                "lines": [{"request_line_id": request["lines"][0]["id"], "quantity": 3}],
            })
        with pytest.raises(PermissionError):
            await get_request(db, other, request["id"])
        with pytest.raises(PermissionError):
            await save_receipt(db, other, {
                "request_id": request["id"],
                "lines": [{"request_line_id": request["lines"][0]["id"], "quantity": 1}],
            })

    await engine.dispose()
