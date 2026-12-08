"""Department routes (identity_hr)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, require_permission
from app.api.schemas.envelope import DataResponse, ListPage
from app.core.framework.models.auth import User
from app.core.security import CurrentUser
from app.modules.identity_hr.models.department import Department
from app.modules.identity_hr.schemas import DepartmentCreate, DepartmentListItem, DepartmentUpdate
from app.modules.identity_hr.services import DepartmentService

router = APIRouter(prefix="/departments", tags=["departments"])


@router.get("", response_model=ListPage[DepartmentListItem])
async def list_departments(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_permission("department", "read")),
    db: AsyncSession = Depends(get_db),
):
    total = await db.scalar(select(func.count(Department.id)))
    rows = (
        await db.scalars(
            select(Department)
            .order_by(Department.name)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return ListPage[DepartmentListItem](
        data=[DepartmentListItem.model_validate(row) for row in rows],
        total=total or 0,
        page=page,
        page_size=page_size,
    )


@router.post("", status_code=201, response_model=DataResponse[DepartmentListItem])
async def create_department(
    payload: DepartmentCreate,
    current_user: CurrentUser = Depends(require_permission("department", "create")),
    db: AsyncSession = Depends(get_db),
):
    record = await DepartmentService.create(db, current_user, payload.model_dump())
    return DataResponse[DepartmentListItem](
        message="Department created", data=DepartmentListItem.model_validate(record)
    )


@router.patch("/{department_id}", response_model=DataResponse[DepartmentListItem])
async def update_department(
    department_id: str,
    payload: DepartmentUpdate,
    current_user: CurrentUser = Depends(require_permission("department", "update")),
    db: AsyncSession = Depends(get_db),
):
    record = await DepartmentService.update(
        db, current_user, department_id, payload.model_dump(exclude_unset=True)
    )
    return DataResponse[DepartmentListItem](
        message="Department updated", data=DepartmentListItem.model_validate(record)
    )
