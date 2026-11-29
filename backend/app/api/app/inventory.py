from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db
from app.core.security import CurrentUser, require_authenticated_user
from app.modules.inventory import services


async def _require_inventory_access(
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        await services.require_inventory_access(db, user)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


router = APIRouter(
    prefix="/inventory",
    tags=["inventory"],
    dependencies=[Depends(_require_inventory_access)],
)


def _raise(exc: Exception) -> None:
    if isinstance(exc, LookupError):
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if isinstance(exc, PermissionError):
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    raise exc


async def _run(call):
    try:
        return await call
    except (LookupError, PermissionError, ValueError) as exc:
        _raise(exc)


@router.get("/items")
async def list_items(
    active_only: bool = False,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await services.list_items(db, user, active_only)}


@router.get("/items/reorder-alerts")
async def list_reorder_alerts(
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await services.list_reorder_alerts(db, user)}


@router.post("/items")
async def create_item(
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_item(db, user, payload))}


@router.put("/items/{item_id}")
async def update_item(
    item_id: str,
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_item(db, user, payload, item_id))}


@router.post("/items/{item_id}/opening-balance")
async def opening_balance(
    item_id: str,
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    quantity = payload.get("quantity")
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        raise HTTPException(status_code=400, detail="Opening quantity must be a whole number")
    return {"data": await _run(services.record_opening_balance(db, user, item_id, quantity, payload.get("reason")))}


@router.get("/groups")
async def list_groups(
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await services.list_groups(db, user)}


@router.post("/groups")
async def create_group(
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_group(db, user, payload))}


@router.put("/groups/{group_id}")
async def update_group(
    group_id: str,
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_group(db, user, payload, group_id))}


@router.get("/purchase-requests")
async def list_requests(
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await services.list_requests(db, user)}


@router.post("/purchase-requests")
async def create_request(
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_request(db, user, payload))}


@router.get("/purchase-requests/{request_id}")
async def get_request(
    request_id: str,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.get_request(db, user, request_id))}


@router.put("/purchase-requests/{request_id}")
async def update_request(
    request_id: str,
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_request(db, user, payload, request_id))}


@router.post("/purchase-requests/{request_id}/action")
async def request_action(
    request_id: str,
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    action = str(payload.get("action", ""))
    return {"data": await _run(services.request_action(db, user, request_id, action, payload.get("reason")))}


@router.get("/receipts")
async def list_receipts(
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await services.list_receipts(db, user)}


@router.post("/receipts")
async def create_receipt(
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_receipt(db, user, payload))}


@router.get("/receipts/{receipt_id}")
async def get_receipt(
    receipt_id: str,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.get_receipt(db, user, receipt_id))}


@router.put("/receipts/{receipt_id}")
async def update_receipt(
    receipt_id: str,
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_receipt(db, user, payload, receipt_id))}


@router.post("/receipts/{receipt_id}/action")
async def receipt_action(
    receipt_id: str,
    payload: dict[str, Any],
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    action = str(payload.get("action", ""))
    return {"data": await _run(services.receipt_action(db, user, receipt_id, action, payload.get("reason")))}
