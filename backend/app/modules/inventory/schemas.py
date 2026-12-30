"""Explicit request and response schemas for inventory.

Request fields are optional where the service validates them, so the service keeps its
own messages. Unknown request keys are ignored, as before.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class _Write(BaseModel):
    model_config = ConfigDict(extra="ignore")


class ItemGroupWrite(_Write):
    name: Optional[str] = None
    description: Optional[str] = None


class ItemWrite(_Write):
    code: Optional[str] = None
    name: Optional[str] = None
    group_id: Optional[str] = None
    unit: Optional[str] = None
    reorder_level: Optional[int] = None
    is_active: Optional[bool] = None


class OpeningBalanceWrite(_Write):
    quantity: Optional[int] = None
    reason: Optional[str] = None


class PurchaseRequestLineWrite(_Write):
    item_id: Optional[str] = None
    quantity: Optional[int] = None
    note: Optional[str] = None


class PurchaseRequestWrite(_Write):
    notes: Optional[str] = None
    lines: Optional[list[PurchaseRequestLineWrite]] = None


class PurchaseReceiptLineWrite(_Write):
    request_line_id: Optional[str] = None
    quantity: Optional[int] = None
    note: Optional[str] = None


class PurchaseReceiptWrite(_Write):
    request_id: Optional[str] = None
    notes: Optional[str] = None
    lines: Optional[list[PurchaseReceiptLineWrite]] = None


class WorkflowActionWrite(_Write):
    action: Optional[str] = None
    reason: Optional[str] = None


class ItemGroupRead(BaseModel):
    id: str
    name: Optional[str] = None
    description: Optional[str] = None


class ItemRead(BaseModel):
    id: str
    code: Optional[str] = None
    name: Optional[str] = None
    group_id: Optional[str] = None
    group_name: Optional[str] = None
    unit: Optional[str] = None
    on_hand: int
    reorder_level: Optional[int] = None
    reorder_alert: bool
    is_active: Optional[bool] = None
    opening_balance_recorded: Optional[bool] = None
    updated_at: Optional[datetime] = None


class PurchaseRequestLineRead(BaseModel):
    id: str
    item_id: Optional[str] = None
    item_name: Optional[str] = None
    item_code: Optional[str] = None
    unit: Optional[str] = None
    quantity: Optional[int] = None
    received_quantity: int
    note: Optional[str] = None


class PurchaseRequestRead(BaseModel):
    id: str
    requester_id: Optional[str] = None
    status: Optional[str] = None
    progress: Optional[str] = None
    notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    submitted_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    lines: list[PurchaseRequestLineRead]


class PurchaseReceiptLineRead(BaseModel):
    id: str
    request_line_id: Optional[str] = None
    item_id: Optional[str] = None
    item_name: Optional[str] = None
    quantity: Optional[int] = None


class PurchaseReceiptRead(BaseModel):
    id: str
    request_id: Optional[str] = None
    request_status: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    submitted_at: Optional[datetime] = None
    confirmed_at: Optional[datetime] = None
    lines: list[PurchaseReceiptLineRead]
