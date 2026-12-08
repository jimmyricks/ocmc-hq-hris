"""Standard response envelope used by the explicit admin routes."""

from typing import Generic, Literal, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiEnvelope(BaseModel, Generic[T]):
    status: Literal["success", "error"]
    message: str
    data: Optional[T] = None


class DataEnvelope(BaseModel, Generic[T]):
    """Envelope for routes that return status and data without a message."""

    status: Literal["success", "error"]
    data: Optional[T] = None
