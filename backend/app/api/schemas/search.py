"""Search schemas for the explicit /api/features/search route."""

from typing import Literal

from pydantic import BaseModel


class SearchHitRead(BaseModel):
    entity: str
    entity_label: str
    id: str
    label: str


class SearchResultsRead(BaseModel):
    status: Literal["success"] = "success"
    query: str
    data: list[SearchHitRead]
    total: int
    page: int
    page_size: int
