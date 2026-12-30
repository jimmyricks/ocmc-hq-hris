from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.workflows.workflow_ledger_service import log_workflow_transition
from app.core.framework.models.workflow import Workflow
from app.core.security import CurrentUser, is_system_admin_user
from app.infrastructure.database.repositories.workflow_repository import WorkflowRepository
from app.modules.collaboration_audit.services import AuditLogService
from app.modules.inventory.models import (
    InventoryItem,
    ItemGroup,
    PurchaseReceipt,
    PurchaseReceiptLine,
    PurchaseRequest,
    PurchaseRequestLine,
    StockMovement,
)
from app.modules.workspaces.services import WorkspaceService


def _id() -> str:
    return str(uuid4())


def _admin(user: CurrentUser) -> bool:
    return is_system_admin_user(user)


def _require_admin(user: CurrentUser) -> None:
    if not _admin(user):
        raise PermissionError("System administrator access required")


async def require_inventory_access(db: AsyncSession, user: CurrentUser) -> None:
    if _admin(user) or WorkspaceService.is_supervisor(user.roles):
        return
    raise PermissionError(
        "Inventory Management is available to supervisors and system administrators"
    )


async def _audit(db: AsyncSession, entity: str, record_id: str, action: str, user: CurrentUser, old=None, new=None) -> None:
    await AuditLogService.log_event(
        db,
        entity=entity,
        record_id=record_id,
        action=action,
        actor_id=user.id,
        old_values=old,
        new_values=new,
    )


def _item_dict(item: InventoryItem, balance: int, group: ItemGroup | None = None) -> dict:
    return {
        "id": item.id,
        "code": item.code,
        "name": item.name,
        "group_id": item.group_id,
        "group_name": group.name if group else None,
        "unit": item.unit,
        "on_hand": balance,
        "reorder_level": item.reorder_level,
        "reorder_alert": item.reorder_level > 0 and balance <= item.reorder_level,
        "is_active": item.is_active,
        "opening_balance_recorded": item.opening_balance_recorded,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


async def list_items(
    db: AsyncSession,
    user: CurrentUser,
    active_only: bool = False,
    search: str | None = None,
    page: int = 1,
    page_size: int | None = None,
) -> list[dict] | dict:
    await require_inventory_access(db, user)
    balance = (
        select(func.coalesce(func.sum(StockMovement.quantity_delta), 0))
        .where(StockMovement.item_id == InventoryItem.id)
        .correlate(InventoryItem)
        .scalar_subquery()
    )
    query = (
        select(InventoryItem, ItemGroup, balance)
        .join(ItemGroup, ItemGroup.id == InventoryItem.group_id)
        .order_by(InventoryItem.updated_at.desc(), InventoryItem.name)
    )
    if active_only:
        query = query.where(InventoryItem.is_active.is_(True))
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.where(
            or_(
                InventoryItem.name.ilike(pattern),
                InventoryItem.code.ilike(pattern),
                ItemGroup.name.ilike(pattern),
            )
        )
    if page_size is not None:
        total = await db.scalar(
            select(func.count()).select_from(query.order_by(None).subquery())
        )
        query = query.offset((page - 1) * page_size).limit(page_size)
        rows = (await db.execute(query)).all()
        return {
            "items": [_item_dict(item, int(stock), group) for item, group, stock in rows],
            "total": total or 0,
        }
    return [
        _item_dict(item, int(stock), group)
        for item, group, stock in (await db.execute(query)).all()
    ]


async def list_reorder_alerts(db: AsyncSession, user: CurrentUser) -> list[dict]:
    await require_inventory_access(db, user)
    balance = (
        select(func.coalesce(func.sum(StockMovement.quantity_delta), 0))
        .where(StockMovement.item_id == InventoryItem.id)
        .correlate(InventoryItem)
        .scalar_subquery()
    )
    query = (
        select(InventoryItem, ItemGroup, balance)
        .join(ItemGroup, ItemGroup.id == InventoryItem.group_id)
        .where(
            InventoryItem.is_active.is_(True),
            InventoryItem.reorder_level > 0,
            balance <= InventoryItem.reorder_level,
        )
        .order_by(InventoryItem.updated_at.desc(), InventoryItem.name)
    )
    return [
        _item_dict(item, int(stock), group)
        for item, group, stock in (await db.execute(query)).all()
    ]


async def list_groups(db: AsyncSession, user: CurrentUser) -> list[dict]:
    await require_inventory_access(db, user)
    groups = (await db.scalars(select(ItemGroup).order_by(ItemGroup.name))).all()
    return [{"id": group.id, "name": group.name, "description": group.description} for group in groups]


async def save_group(db: AsyncSession, user: CurrentUser, data: dict, group_id: str | None = None) -> dict:
    _require_admin(user)
    name = str(data.get("name", "")).strip()
    if not name:
        raise ValueError("Group name is required")
    group = await db.get(ItemGroup, group_id) if group_id else ItemGroup(id=_id(), created_by=user.id)
    if not group:
        raise LookupError("Item group not found")
    duplicate = await db.scalar(
        select(ItemGroup.id).where(ItemGroup.name == name, ItemGroup.id != group.id)
    )
    if duplicate:
        raise ValueError("An item group with this name already exists")
    group.name = name
    group.description = (data.get("description") or "").strip() or None
    group.last_modified_by = user.id
    db.add(group)
    await db.flush()
    await _audit(db, "inventory_item_group", group.id, "updated" if group_id else "created", user)
    await db.commit()
    return {"id": group.id, "name": group.name, "description": group.description}


async def save_item(db: AsyncSession, user: CurrentUser, data: dict, item_id: str | None = None) -> dict:
    _require_admin(user)
    code = str(data.get("code", "")).strip()
    name = str(data.get("name", "")).strip()
    unit = str(data.get("unit", "each")).strip()
    group_id = str(data.get("group_id", "")).strip()
    reorder_level = data.get("reorder_level")
    if not code or not name or not unit or not group_id:
        raise ValueError("Code, name, group, and unit are required")
    if not await db.get(ItemGroup, group_id):
        raise ValueError("Select a valid item group")

    item = await db.get(InventoryItem, item_id) if item_id else InventoryItem(
        id=_id(), created_by=user.id
    )
    if not item:
        raise LookupError("Inventory item not found")
    if reorder_level is None:
        if "reorder_level" in data:
            raise ValueError("Reorder level must be a whole number of zero or greater")
        reorder_level = item.reorder_level if item_id else 0
    if isinstance(reorder_level, bool) or not isinstance(reorder_level, int) or reorder_level < 0:
        raise ValueError("Reorder level must be a whole number of zero or greater")
    duplicate = await db.scalar(
        select(InventoryItem.id).where(
            (InventoryItem.code == code) | (InventoryItem.name == name),
            InventoryItem.id != item.id,
        )
    )
    if duplicate:
        raise ValueError("An item with this code or name already exists")
    item.code = code
    item.name = name
    item.group_id = group_id
    item.unit = unit
    item.reorder_level = reorder_level
    item.is_active = bool(data.get("is_active", item.is_active if item_id else True))
    item.last_modified_by = user.id
    db.add(item)
    await db.flush()
    await _audit(db, "inventory_item", item.id, "updated" if item_id else "created", user)
    await db.commit()
    return _item_dict(item, await _item_balance(db, item.id), await db.get(ItemGroup, group_id))


async def _item_balance(db: AsyncSession, item_id: str) -> int:
    balance = await db.scalar(
        select(func.coalesce(func.sum(StockMovement.quantity_delta), 0)).where(
            StockMovement.item_id == item_id
        )
    )
    return int(balance or 0)


async def record_opening_balance(db: AsyncSession, user: CurrentUser, item_id: str, quantity: int, reason: str | None) -> dict:
    _require_admin(user)
    if isinstance(quantity, bool) or quantity < 0:
        raise ValueError("Opening quantity must be zero or greater")
    item = await db.scalar(
        select(InventoryItem).where(InventoryItem.id == item_id).with_for_update()
    )
    if not item:
        raise LookupError("Inventory item not found")
    if item.opening_balance_recorded:
        raise ValueError("An opening balance has already been recorded for this item")
    item.opening_balance_recorded = True
    item.last_modified_by = user.id
    if quantity:
        db.add(
            StockMovement(
                id=_id(),
                item_id=item.id,
                quantity_delta=quantity,
                source_type="opening_balance",
                source_id=item.id,
                reason=(reason or "").strip() or None,
                created_by=user.id,
                last_modified_by=user.id,
            )
        )
    await db.flush()
    await _audit(db, "inventory_item", item.id, "opening_balance_recorded", user, new={"quantity": quantity, "reason": reason})
    await db.commit()
    group = await db.get(ItemGroup, item.group_id)
    return _item_dict(item, await _item_balance(db, item.id), group)


async def _request_data(
    db: AsyncSession,
    request: PurchaseRequest,
    *,
    prefetched_lines: list[PurchaseRequestLine] | None = None,
    prefetched_items: dict | None = None,
    prefetched_received: dict | None = None,
) -> dict:
    if prefetched_lines is not None:
        lines = prefetched_lines
    else:
        lines = (await db.scalars(
            select(PurchaseRequestLine).where(PurchaseRequestLine.request_id == request.id)
        )).all()
    item_ids = [line.item_id for line in lines]
    if prefetched_items is not None:
        items = prefetched_items
    else:
        items = {item.id: item for item in (await db.scalars(select(InventoryItem).where(InventoryItem.id.in_(item_ids)))).all()} if item_ids else {}
    if prefetched_received is not None:
        received = prefetched_received
    else:
        received_rows = await db.execute(
            select(PurchaseReceiptLine.request_line_id, func.coalesce(func.sum(PurchaseReceiptLine.quantity), 0))
            .join(PurchaseReceipt, PurchaseReceipt.id == PurchaseReceiptLine.receipt_id)
            .where(
                PurchaseReceipt.request_id == request.id,
                PurchaseReceipt.status == "confirmed",
            )
            .group_by(PurchaseReceiptLine.request_line_id)
        )
        received = dict(received_rows.all())
    return {
        "id": request.id,
        "requester_id": request.requester_id,
        "status": request.status,
        "progress": _request_progress(lines, received),
        "notes": request.notes,
        "rejection_reason": request.rejection_reason,
        "submitted_at": request.submitted_at,
        "approved_at": request.approved_at,
        "updated_at": request.updated_at.isoformat() if request.updated_at else None,
        "lines": [
            {
                "id": line.id,
                "item_id": line.item_id,
                "item_name": items.get(line.item_id).name if items.get(line.item_id) else None,
                "item_code": items.get(line.item_id).code if items.get(line.item_id) else None,
                "unit": items.get(line.item_id).unit if items.get(line.item_id) else None,
                "quantity": line.quantity,
                "received_quantity": int(received.get(line.id, 0)),
                "note": line.note,
            }
            for line in lines
        ],
    }


def _request_progress(lines: list[PurchaseRequestLine], received: dict) -> str:
    if not lines or not any(int(received.get(line.id, 0)) for line in lines):
        return "awaiting_receipt"
    return "fully_received" if all(int(received.get(line.id, 0)) >= line.quantity for line in lines) else "partially_received"


async def list_requests(
    db: AsyncSession,
    user: CurrentUser,
    page: int = 1,
    page_size: int | None = None,
) -> list[dict] | dict:
    await require_inventory_access(db, user)
    query = select(PurchaseRequest).order_by(PurchaseRequest.updated_at.desc())
    if not _admin(user):
        query = query.where(PurchaseRequest.requester_id == user.id)
    total = None
    if page_size is not None:
        total = await db.scalar(select(func.count()).select_from(query.subquery()))
        query = query.offset((page - 1) * page_size).limit(page_size)
    requests = list((await db.scalars(query)).all())
    if not requests:
        result: list[dict] = []
    else:
        request_ids = [request.id for request in requests]
        all_lines = list((await db.scalars(
            select(PurchaseRequestLine).where(PurchaseRequestLine.request_id.in_(request_ids))
        )).all())
        item_ids = list({line.item_id for line in all_lines})
        items = {
            item.id: item
            for item in (await db.scalars(select(InventoryItem).where(InventoryItem.id.in_(item_ids)))).all()
        } if item_ids else {}
        received_rows = await db.execute(
            select(PurchaseReceiptLine.request_line_id, func.coalesce(func.sum(PurchaseReceiptLine.quantity), 0))
            .join(PurchaseReceipt, PurchaseReceipt.id == PurchaseReceiptLine.receipt_id)
            .where(
                PurchaseReceipt.request_id.in_(request_ids),
                PurchaseReceipt.status == "confirmed",
            )
            .group_by(PurchaseReceiptLine.request_line_id)
        )
        received = dict(received_rows.all())
        lines_by_request: dict[str, list[PurchaseRequestLine]] = {}
        for line in all_lines:
            lines_by_request.setdefault(line.request_id, []).append(line)
        result = [
            await _request_data(
                db,
                request,
                prefetched_lines=lines_by_request.get(request.id, []),
                prefetched_items=items,
                prefetched_received=received,
            )
            for request in requests
        ]
    if page_size is None:
        return result
    return {"items": result, "total": total or 0, "page": page, "page_size": page_size}


async def get_request(db: AsyncSession, user: CurrentUser, request_id: str) -> dict:
    await require_inventory_access(db, user)
    request = await db.get(PurchaseRequest, request_id)
    if not request:
        raise LookupError("Purchase request not found")
    if not _admin(user) and request.requester_id != user.id:
        raise PermissionError("You cannot access this purchase request")
    return await _request_data(db, request)


async def _replace_request_lines(db: AsyncSession, request: PurchaseRequest, lines: list[dict], user: CurrentUser) -> None:
    if not lines:
        raise ValueError("Add at least one item")
    item_ids: set[str] = set()
    old_lines = (await db.scalars(select(PurchaseRequestLine).where(PurchaseRequestLine.request_id == request.id))).all()
    for line in old_lines:
        await db.delete(line)
    for line in lines:
        item_id = str(line.get("item_id", ""))
        quantity = line.get("quantity")
        if item_id in item_ids:
            raise ValueError("Each item can appear only once in a request")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("Requested quantities must be positive whole numbers")
        item = await db.get(InventoryItem, item_id)
        if not item or not item.is_active:
            raise ValueError("Select an active inventory item")
        item_ids.add(item_id)
        db.add(PurchaseRequestLine(
            id=_id(),
            request_id=request.id,
            item_id=item_id,
            quantity=quantity,
            note=(line.get("note") or "").strip() or None,
            created_by=user.id,
            last_modified_by=user.id,
        ))


async def save_request(db: AsyncSession, user: CurrentUser, data: dict, request_id: str | None = None) -> dict:
    await require_inventory_access(db, user)
    request = await db.get(PurchaseRequest, request_id) if request_id else PurchaseRequest(
        id=_id(), requester_id=user.id, status="draft", created_by=user.id
    )
    if not request:
        raise LookupError("Purchase request not found")
    if request.requester_id != user.id or request.status != "draft":
        raise PermissionError("Only the requester can edit a draft purchase request")
    request.notes = (data.get("notes") or "").strip() or None
    request.last_modified_by = user.id
    db.add(request)
    await db.flush()
    await _replace_request_lines(db, request, data.get("lines") or [], user)
    await db.flush()
    await _audit(db, "purchase_request", request.id, "updated" if request_id else "created", user)
    await db.commit()
    return await _request_data(db, request)


async def _transition(db: AsyncSession, user: CurrentUser, entity: str, record, action: str) -> str:
    repo = WorkflowRepository(db)
    workflow = await repo.get_workflow(entity)
    if not workflow:
        raise ValueError(f"No workflow configured for {entity}")
    valid, target, error = await repo.validate_transition(
        entity,
        record.status,
        action,
        user,
        record.id,
        workflow=workflow,
        doc=record,
    )
    if not valid or not target:
        raise PermissionError(error or "Workflow action is not allowed")
    previous = record.status
    record.status = target
    record.last_modified_by = user.id
    await log_workflow_transition(
        entity_type=entity,
        record_id=record.id,
        previous_state=previous,
        next_state=target,
        action=action,
        changed_by=user.id,
        db=db,
        notes="Inventory workflow transition",
    )
    return target


async def request_action(db: AsyncSession, user: CurrentUser, request_id: str, action: str, reason: str | None = None) -> dict:
    await require_inventory_access(db, user)
    request = await db.scalar(select(PurchaseRequest).where(PurchaseRequest.id == request_id).with_for_update())
    if not request:
        raise LookupError("Purchase request not found")
    if action != "submit_for_approval":
        _require_admin(user)
    elif request.requester_id != user.id:
        raise PermissionError("Only the requester can submit this purchase request")
    target = await _transition(db, user, "purchase_request", request, action)
    if target == "pending_approval":
        request.submitted_at = datetime.utcnow()
    elif target == "approved":
        request.approved_at = datetime.utcnow()
        request.approved_by = user.id
    elif target == "rejected":
        request.rejection_reason = (reason or "").strip() or None
    await _audit(db, "purchase_request", request.id, action, user, new={"status": target, "reason": reason})
    await db.commit()
    return await _request_data(db, request)


async def _confirmed_quantities(db: AsyncSession, request_id: str) -> dict[str, int]:
    result = await db.execute(
        select(PurchaseReceiptLine.request_line_id, func.sum(PurchaseReceiptLine.quantity))
        .join(PurchaseReceipt, PurchaseReceipt.id == PurchaseReceiptLine.receipt_id)
        .where(
            PurchaseReceipt.request_id == request_id,
            PurchaseReceipt.status == "confirmed",
        )
        .group_by(PurchaseReceiptLine.request_line_id)
    )
    return {line_id: int(quantity) for line_id, quantity in result.all()}


async def _receipt_data(db: AsyncSession, receipt: PurchaseReceipt) -> dict:
    request = await db.get(PurchaseRequest, receipt.request_id)
    lines = (await db.scalars(select(PurchaseReceiptLine).where(PurchaseReceiptLine.receipt_id == receipt.id))).all()
    items = {item.id: item for item in (await db.scalars(select(InventoryItem).where(InventoryItem.id.in_([line.item_id for line in lines])))).all()} if lines else {}
    return _receipt_data_from_parts(receipt, request, lines, items)


def _receipt_data_from_parts(
    receipt: PurchaseReceipt,
    request: PurchaseRequest | None,
    lines: list[PurchaseReceiptLine],
    items: dict,
) -> dict:
    return {
        "id": receipt.id,
        "request_id": receipt.request_id,
        "request_status": request.status if request else None,
        "status": receipt.status,
        "notes": receipt.notes,
        "rejection_reason": receipt.rejection_reason,
        "submitted_at": receipt.submitted_at,
        "confirmed_at": receipt.confirmed_at,
        "lines": [
            {
                "id": line.id,
                "request_line_id": line.request_line_id,
                "item_id": line.item_id,
                "item_name": items.get(line.item_id).name if items.get(line.item_id) else None,
                "quantity": line.quantity,
            }
            for line in lines
        ],
    }


async def list_receipts(
    db: AsyncSession,
    user: CurrentUser,
    page: int = 1,
    page_size: int | None = None,
) -> list[dict] | dict:
    await require_inventory_access(db, user)
    query = select(PurchaseReceipt).order_by(PurchaseReceipt.created_at.desc())
    if not _admin(user):
        query = query.join(PurchaseRequest, PurchaseRequest.id == PurchaseReceipt.request_id).where(
            PurchaseRequest.requester_id == user.id
        )
    total = None
    if page_size is not None:
        total = await db.scalar(select(func.count()).select_from(query.subquery()))
        query = query.offset((page - 1) * page_size).limit(page_size)
    receipts = list((await db.scalars(query)).all())
    if not receipts:
        result: list[dict] = []
    else:
        receipt_ids = [receipt.id for receipt in receipts]
        request_ids = list({receipt.request_id for receipt in receipts})
        all_lines = list((await db.scalars(
            select(PurchaseReceiptLine).where(PurchaseReceiptLine.receipt_id.in_(receipt_ids))
        )).all())
        item_ids = list({line.item_id for line in all_lines})
        items = {
            item.id: item
            for item in (await db.scalars(select(InventoryItem).where(InventoryItem.id.in_(item_ids)))).all()
        } if item_ids else {}
        requests = {
            request.id: request
            for request in (await db.scalars(select(PurchaseRequest).where(PurchaseRequest.id.in_(request_ids)))).all()
        } if request_ids else {}
        lines_by_receipt: dict[str, list[PurchaseReceiptLine]] = {}
        for line in all_lines:
            lines_by_receipt.setdefault(line.receipt_id, []).append(line)
        result = [
            _receipt_data_from_parts(receipt, requests.get(receipt.request_id), lines_by_receipt.get(receipt.id, []), items)
            for receipt in receipts
        ]
    if page_size is None:
        return result
    return {"items": result, "total": total or 0, "page": page, "page_size": page_size}


async def get_receipt(db: AsyncSession, user: CurrentUser, receipt_id: str) -> dict:
    await require_inventory_access(db, user)
    receipt = await db.get(PurchaseReceipt, receipt_id)
    if not receipt:
        raise LookupError("Receipt not found")
    request = await db.get(PurchaseRequest, receipt.request_id)
    if not _admin(user) and (not request or request.requester_id != user.id):
        raise PermissionError("You cannot access this receipt")
    return await _receipt_data(db, receipt)


async def save_receipt(db: AsyncSession, user: CurrentUser, data: dict, receipt_id: str | None = None) -> dict:
    _require_admin(user)
    request_id = str(data.get("request_id", ""))
    receipt = await db.get(PurchaseReceipt, receipt_id) if receipt_id else None
    if receipt_id and not receipt:
        raise LookupError("Receipt not found")
    if receipt and (receipt.status != "draft" or (request_id and request_id != receipt.request_id)):
        raise ValueError("Only a draft receipt can be edited")
    request_id = receipt.request_id if receipt else request_id
    request = await db.get(PurchaseRequest, request_id)
    if not request or request.status != "approved":
        raise ValueError("Receipts can only be created for approved purchase requests")
    request_lines = (await db.scalars(select(PurchaseRequestLine).where(PurchaseRequestLine.request_id == request.id))).all()
    request_line_map = {line.id: line for line in request_lines}
    confirmed = await _confirmed_quantities(db, request.id)
    lines = data.get("lines") or []
    if not lines:
        raise ValueError("Add at least one received item")
    if not receipt:
        receipt = PurchaseReceipt(
            id=_id(),
            request_id=request.id,
            status="draft",
            created_by=user.id,
        )
    receipt.notes = (data.get("notes") or "").strip() or None
    receipt.last_modified_by = user.id
    db.add(receipt)
    await db.flush()
    old_lines = (await db.scalars(select(PurchaseReceiptLine).where(PurchaseReceiptLine.receipt_id == receipt.id))).all()
    for line in old_lines:
        await db.delete(line)
    seen: set[str] = set()
    for line_data in lines:
        request_line_id = str(line_data.get("request_line_id", ""))
        quantity = line_data.get("quantity")
        request_line = request_line_map.get(request_line_id)
        if not request_line or request_line_id in seen:
            raise ValueError("Receipt lines must refer to unique items in the selected purchase request")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("Received quantities must be positive whole numbers")
        if quantity > request_line.quantity - confirmed.get(request_line_id, 0):
            raise ValueError("Received quantity exceeds the remaining approved quantity")
        seen.add(request_line_id)
        db.add(PurchaseReceiptLine(
            id=_id(),
            receipt_id=receipt.id,
            request_line_id=request_line.id,
            item_id=request_line.item_id,
            quantity=quantity,
            created_by=user.id,
            last_modified_by=user.id,
        ))
    await db.flush()
    await _audit(db, "purchase_receipt", receipt.id, "updated" if receipt_id else "created", user)
    await db.commit()
    return await _receipt_data(db, receipt)


async def receipt_action(db: AsyncSession, user: CurrentUser, receipt_id: str, action: str, reason: str | None = None) -> dict:
    _require_admin(user)
    receipt = await db.scalar(select(PurchaseReceipt).where(PurchaseReceipt.id == receipt_id).with_for_update())
    if not receipt:
        raise LookupError("Receipt not found")
    request = await db.scalar(select(PurchaseRequest).where(PurchaseRequest.id == receipt.request_id).with_for_update())
    if not request:
        raise LookupError("Purchase request not found")
    if action == "confirm_receipt":
        lines = (await db.scalars(select(PurchaseReceiptLine).where(PurchaseReceiptLine.receipt_id == receipt.id))).all()
        if not lines:
            raise ValueError("Add received items before confirming")
        request_lines = {line.id: line for line in (await db.scalars(select(PurchaseRequestLine).where(PurchaseRequestLine.request_id == request.id))).all()}
        confirmed = await _confirmed_quantities(db, request.id)
        items: dict[str, InventoryItem] = {}
        for line in lines:
            request_line = request_lines.get(line.request_line_id)
            if not request_line or request_line.item_id != line.item_id:
                raise ValueError("Receipt does not match its purchase request")
            if line.quantity > request_line.quantity - confirmed.get(request_line.id, 0):
                raise ValueError("Confirmed receipts would exceed the approved quantity")
            item = await db.scalar(select(InventoryItem).where(InventoryItem.id == line.item_id).with_for_update())
            if not item:
                raise LookupError("Inventory item not found")
            items[item.id] = item
    target = await _transition(db, user, "purchase_receipt", receipt, action)
    if target == "pending_confirmation":
        receipt.submitted_at = datetime.utcnow()
    elif target == "confirmed":
        receipt.confirmed_at = datetime.utcnow()
        receipt.confirmed_by = user.id
        for line in lines:
            item = items[line.item_id]
            db.add(StockMovement(
                id=_id(),
                item_id=item.id,
                quantity_delta=line.quantity,
                source_type="receipt_line",
                source_id=line.id,
                reason=f"Receipt {receipt.id}",
                created_by=user.id,
                last_modified_by=user.id,
            ))
    elif target == "rejected":
        receipt.rejection_reason = (reason or "").strip() or None
    await _audit(db, "purchase_receipt", receipt.id, action, user, new={"status": target, "reason": reason})
    await db.commit()
    return await _receipt_data(db, receipt)
