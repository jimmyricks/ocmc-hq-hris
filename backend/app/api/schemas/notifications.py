"""Notification schemas for the explicit /api/notifications routes."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class NotificationCatalogEntryRead(BaseModel):
    catalog_id: str
    title: str
    description: str
    entity_type: str
    event: str
    category: str


class NotificationSubscriptionRead(BaseModel):
    id: str
    user_id: str
    entity_type: str
    entity_id: Optional[str] = None
    event: str
    recipient_email: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    catalog_id: Optional[str] = None


class SubscribeNotificationWrite(BaseModel):
    model_config = ConfigDict(extra="ignore")

    catalog_id: str


class MessageRead(BaseModel):
    status: str = "success"
    message: str
