"""
Global Search
=============
Name and title search across the explicitly searchable entities (projects and
tasks). Permission and row scope are enforced in SearchService.

    GET /search?q={query}&entity={filter}&page={n}&page_size={n}
"""
from dataclasses import asdict
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_rbac_service, get_row_scope_service
from app.api.schemas.search import SearchHitRead, SearchResultsRead
from app.application.services.access_control.rbac_service import RBACAppService
from app.application.services.access_control.row_scope_service import RowScopeService
from app.application.services.search.search_service import SearchService
from app.core.database import get_db
from app.core.security import CurrentUser, require_authenticated_user

router = APIRouter(prefix="/search", tags=["search"])

_DEFAULT_PAGE_SIZE = 20
_MAX_PAGE_SIZE = 100


@router.get("", name="global_search", response_model=SearchResultsRead)
async def search(
    q: str = Query(..., min_length=1, description="Search query"),
    entity: Optional[str] = Query(None, description="Limit search to a specific entity"),
    page: int = Query(1, ge=1),
    page_size: int = Query(_DEFAULT_PAGE_SIZE, ge=1, le=_MAX_PAGE_SIZE),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    rbac: RBACAppService = Depends(get_rbac_service),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Search projects and tasks the user can read."""
    hits, total = await SearchService(db, rbac, row_scope_service).search(
        current_user, q, entity, page, page_size
    )
    return SearchResultsRead(
        query=q,
        data=[SearchHitRead(**asdict(hit)) for hit in hits],
        total=total,
        page=page,
        page_size=page_size,
    )
