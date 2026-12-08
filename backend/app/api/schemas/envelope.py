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


class DataResponse(BaseModel, Generic[T]):
    """Success envelope for single-record responses."""

    status: str = "success"
    message: Optional[str] = None
    data: T


class DataOnly(BaseModel, Generic[T]):
    """Envelope for routes that return only a data key."""

    data: T


class ListPage(BaseModel, Generic[T]):
    """Success envelope for paginated list responses."""

    status: str = "success"
    data: list[T]
    total: int
    page: int
    page_size: int


class ItemsPage(BaseModel, Generic[T]):
    """Paged items for list routes that return the total in the body."""

    total: int
    page: int
    page_size: int
    items: list[T]


class PagedEnvelope(BaseModel, Generic[T]):
    """Envelope for list routes whose paging fields are returned only when paging is requested."""

    status: Literal["success", "error"]
    data: list[T] = []
    total: Optional[int] = None
    page: Optional[int] = None
    page_size: Optional[int] = None
