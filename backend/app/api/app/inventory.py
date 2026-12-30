from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db
from app.api.schemas.envelope import DataResponse, PagedEnvelope
from app.core.security import CurrentUser, require_authenticated_user
from app.modules.inventory import services
from app.modules.inventory.schemas import (
    ItemGroupRead,
    ItemGroupWrite,
    ItemRead,
    ItemWrite,
    OpeningBalanceWrite,
    PurchaseReceiptRead,
    PurchaseReceiptWrite,
    PurchaseRequestRead,
    PurchaseRequestWrite,
    WorkflowActionWrite,
)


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


@router.get("/items", response_model=PagedEnvelope[ItemRead])
async def list_items(
    active_only: bool = False,
    search: str | None = Query(None, max_length=100),
    page: int = Query(1, ge=1),
    page_size: int | None = Query(None, ge=1, le=100),
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    result = await services.list_items(
        db, user, active_only, search=search, page=page, page_size=page_size
    )
    if isinstance(result, dict):
        return {
            "status": "success",
            "data": result["items"],
            "total": result["total"],
            "page": page,
            "page_size": page_size,
        }
    return {"status": "success", "data": result}


@router.get("/items/reorder-alerts", response_model=DataResponse[list[ItemRead]])
async def list_reorder_alerts(
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await services.list_reorder_alerts(db, user)}


@router.post("/items", response_model=DataResponse[ItemRead])
async def create_item(
    payload: ItemWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_item(db, user, payload.model_dump(exclude_unset=True)))}


@router.put("/items/{item_id}", response_model=DataResponse[ItemRead])
async def update_item(
    item_id: str,
    payload: ItemWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_item(db, user, payload.model_dump(exclude_unset=True), item_id))}


@router.post("/items/{item_id}/opening-balance", response_model=DataResponse[ItemRead])
async def opening_balance(
    item_id: str,
    payload: OpeningBalanceWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.quantity is None:
        raise HTTPException(status_code=400, detail="Opening quantity must be a whole number")
    return {"data": await _run(services.record_opening_balance(db, user, item_id, payload.quantity, payload.reason))}


@router.get("/groups", response_model=DataResponse[list[ItemGroupRead]])
async def list_groups(
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await services.list_groups(db, user)}


@router.post("/groups", response_model=DataResponse[ItemGroupRead])
async def create_group(
    payload: ItemGroupWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_group(db, user, payload.model_dump(exclude_unset=True)))}


@router.put("/groups/{group_id}", response_model=DataResponse[ItemGroupRead])
async def update_group(
    group_id: str,
    payload: ItemGroupWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_group(db, user, payload.model_dump(exclude_unset=True), group_id))}


@router.get("/purchase-requests", response_model=PagedEnvelope[PurchaseRequestRead])
async def list_requests(
    page: int = Query(1, ge=1),
    page_size: int | None = Query(None, ge=1, le=100),
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    result = await services.list_requests(db, user, page=page, page_size=page_size)
    if isinstance(result, dict):
        return {
            "status": "success",
            "data": result["items"],
            "total": result["total"],
            "page": page,
            "page_size": page_size,
        }
    return {"status": "success", "data": result}


@router.post("/purchase-requests", response_model=DataResponse[PurchaseRequestRead])
async def create_request(
    payload: PurchaseRequestWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_request(db, user, payload.model_dump(exclude_unset=True)))}


@router.get("/purchase-requests/{request_id}", response_model=DataResponse[PurchaseRequestRead])
async def get_request(
    request_id: str,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.get_request(db, user, request_id))}


@router.put("/purchase-requests/{request_id}", response_model=DataResponse[PurchaseRequestRead])
async def update_request(
    request_id: str,
    payload: PurchaseRequestWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_request(db, user, payload.model_dump(exclude_unset=True), request_id))}


@router.post("/purchase-requests/{request_id}/action", response_model=DataResponse[PurchaseRequestRead])
async def request_action(
    request_id: str,
    payload: WorkflowActionWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.request_action(db, user, request_id, payload.action or "", payload.reason))}


@router.get("/receipts", response_model=PagedEnvelope[PurchaseReceiptRead])
async def list_receipts(
    page: int = Query(1, ge=1),
    page_size: int | None = Query(None, ge=1, le=100),
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    result = await services.list_receipts(db, user, page=page, page_size=page_size)
    if isinstance(result, dict):
        return {
            "status": "success",
            "data": result["items"],
            "total": result["total"],
            "page": page,
            "page_size": page_size,
        }
    return {"status": "success", "data": result}


@router.post("/receipts", response_model=DataResponse[PurchaseReceiptRead])
async def create_receipt(
    payload: PurchaseReceiptWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_receipt(db, user, payload.model_dump(exclude_unset=True)))}


@router.get("/receipts/{receipt_id}", response_model=DataResponse[PurchaseReceiptRead])
async def get_receipt(
    receipt_id: str,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.get_receipt(db, user, receipt_id))}


@router.put("/receipts/{receipt_id}", response_model=DataResponse[PurchaseReceiptRead])
async def update_receipt(
    receipt_id: str,
    payload: PurchaseReceiptWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.save_receipt(db, user, payload.model_dump(exclude_unset=True), receipt_id))}


@router.post("/receipts/{receipt_id}/action", response_model=DataResponse[PurchaseReceiptRead])
async def receipt_action(
    receipt_id: str,
    payload: WorkflowActionWrite,
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"data": await _run(services.receipt_action(db, user, receipt_id, payload.action or "", payload.reason))}
