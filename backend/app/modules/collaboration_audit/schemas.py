"""Explicit read schemas for the audit log and ledger."""

from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    reference_entity: Optional[str] = None
    reference_id: Optional[str] = None
    action: Optional[str] = None
    old_values: Optional[Any] = None
    new_values: Optional[Any] = None
    actor_id: Optional[str] = None
    ip_address: Optional[str] = None
    timestamp: Optional[datetime] = None
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class LedgerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    reference_entity: Optional[str] = None
    reference_id: Optional[str] = None
    user_id: Optional[str] = None
    amount: Optional[float] = None
    entry_type: Optional[str] = None
    description: Optional[str] = None
    period: Optional[date] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class WorkflowLedgerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    entity_type: Optional[str] = None
    record_id: Optional[str] = None
    previous_state: Optional[str] = None
    next_state: Optional[str] = None
    action: Optional[str] = None
    changed_by: Optional[str] = None
    changed_by_name: Optional[str] = None
    changed_at: Optional[datetime] = None
    triggered_by_entity_type: Optional[str] = None
    triggered_by_record_id: Optional[str] = None
    notes: Optional[str] = None


class ErrorLogSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: Optional[int] = None
    title: Optional[str] = None
    message: Optional[str] = None
    created_at: Optional[datetime] = None


class ErrorLogRead(ErrorLogSummary):
    pass
