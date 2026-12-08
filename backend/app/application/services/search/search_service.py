"""
Search Service
==============
Searches the explicitly searchable entities by name or title. Each entity is
read-permission checked and row-scoped, so a user only finds records they can
open.
"""
from dataclasses import dataclass
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.access_control.rbac_service import RBACAppService
from app.application.services.access_control.row_scope_service import RowScopeService
from app.core.security import CurrentUser
from app.modules.project_tasks.models import Project, Task

SEARCHABLE = {
    "project": ("Project", Project, Project.name),
    "task": ("Task", Task, Task.title),
}


@dataclass
class SearchHit:
    entity: str
    entity_label: str
    id: str
    label: str


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class SearchService:
    def __init__(self, db: AsyncSession, rbac: RBACAppService, row_scope_service: RowScopeService):
        self.db = db
        self.rbac = rbac
        self.row_scope_service = row_scope_service

    async def search(
        self,
        user: CurrentUser,
        query: str,
        entity: Optional[str],
        page: int,
        page_size: int,
    ) -> tuple[list[SearchHit], int]:
        """Return one page of hits and the total count across searchable entities.

        Each source is ordered by its label column, and the sources are
        concatenated in SEARCHABLE order. Fetching the first `page * page_size`
        rows from each source is enough to slice any page of the combined list.
        """
        pattern = f"%{_escape_like(query)}%"
        window = page * page_size
        hits: list[SearchHit] = []
        total = 0
        for name, (label, model, column) in SEARCHABLE.items():
            if entity and entity != name:
                continue
            if not await self.rbac.check_permission(
                user_id=user.id,
                entity=name,
                action="read",
                role_ids=user.role_ids,
                is_superuser=user.is_superuser,
            ):
                continue
            scoped = await self.row_scope_service.apply_scope_to_query(
                select(model), model, name, user.id, user.role_ids, user.roles, user.is_superuser,
            )
            matching = scoped.where(column.ilike(pattern, escape="\\")).order_by(column)
            total += await self.db.scalar(
                select(func.count()).select_from(matching.order_by(None).subquery())
            ) or 0
            rows = (await self.db.scalars(matching.limit(window))).all()
            hits.extend(
                SearchHit(entity=name, entity_label=label, id=row.id, label=getattr(row, column.key) or row.id)
                for row in rows
            )
        return hits[(page - 1) * page_size: window], total
