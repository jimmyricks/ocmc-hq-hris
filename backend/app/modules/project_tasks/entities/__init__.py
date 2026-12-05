"""
Project & Task per-entity API hooks.

Registers the project/task entity APIs used by the generic CRUD layer.
"""
from datetime import date, datetime
from typing import Any

from app.application.services.base_entity_api import BaseEntityAPI, Context, register_entity_api
from app.core.serialization import record_to_dict
from app.core.exceptions import BadRequestError
from app.modules.collaboration_audit.services import AuditLogService
from app.modules.project_tasks.models import Project, Task, TaskAssignment, TaskType
from app.modules.project_tasks.services import ProjectTaskService
from app.modules.project_tasks.project_types import PROJECT_TYPE_DEFAULT, PROJECT_TYPES


class AuditedEntityAPI(BaseEntityAPI):
    """Base API that writes an OcAuditLog row for every create/update/delete."""

    async def before_update(self, record: Any, data: dict[str, Any], ctx: Context) -> dict[str, Any]:
        ctx.extra["old_values"] = record_to_dict(record)
        return data

    async def after_create(self, record: Any, ctx: Context) -> None:
        await AuditLogService.log_event(
            ctx.db,
            entity=ctx.meta.name,
            record_id=record.id,
            action="create",
            actor_id=ctx.user.id,
            old_values=None,
            new_values=record_to_dict(record),
        )
        await ctx.db.commit()

    async def after_update(self, record: Any, ctx: Context) -> None:
        old_values = ctx.extra.get("old_values")
        await AuditLogService.log_event(
            ctx.db,
            entity=ctx.meta.name,
            record_id=record.id,
            action="update",
            actor_id=ctx.user.id,
            old_values=old_values,
            new_values=record_to_dict(record),
        )

    async def after_delete(self, ctx: Context) -> None:
        record_id = ctx.extra.get("record_id")
        old_values = ctx.extra.get("old_values")
        await AuditLogService.log_event(
            ctx.db,
            entity=ctx.meta.name,
            record_id=record_id,
            action="delete",
            actor_id=ctx.user.id,
            old_values=old_values,
            new_values=None,
        )
        await ctx.db.commit()


class ProjectAPI(AuditedEntityAPI):
    """Project business hooks."""

    @staticmethod
    def _validate_project_data(
        data: dict[str, Any], current: Any | None = None
    ) -> dict[str, Any]:
        project_type = data.get(
            "project_type",
            getattr(current, "project_type", PROJECT_TYPE_DEFAULT),
        )
        if project_type not in PROJECT_TYPES:
            raise BadRequestError(
                f"Project type must be one of: {', '.join(PROJECT_TYPES)}"
            )

        start_date = data.get("start_date", getattr(current, "start_date", None))
        end_date = data.get("end_date", getattr(current, "end_date", None))
        is_continuous = data.get(
            "is_continuous", getattr(current, "is_continuous", False)
        )
        if is_continuous:
            end_date = None
            data["end_date"] = None

        def as_date(value: Any) -> date | None:
            if isinstance(value, datetime):
                return value.date()
            if isinstance(value, date):
                return value
            if isinstance(value, str) and value:
                try:
                    return date.fromisoformat(value[:10])
                except ValueError as exc:
                    raise BadRequestError("Project dates must use YYYY-MM-DD") from exc
            return None

        start = as_date(start_date)
        end = as_date(end_date)
        if start and end and end < start:
            raise BadRequestError("Project end date cannot be before its start date")
        return data

    async def before_create(self, data: dict[str, Any], ctx: Context) -> dict[str, Any]:
        data.setdefault("project_type", PROJECT_TYPE_DEFAULT)
        return self._validate_project_data(data)

    async def before_update(
        self, record: Any, data: dict[str, Any], ctx: Context
    ) -> dict[str, Any]:
        data = await super().before_update(record, data, ctx)
        return self._validate_project_data(data, record)


class ProjectMemberAPI(AuditedEntityAPI):
    """Project Member business hooks: set defaults on create."""

    async def before_create(self, data: dict[str, Any], ctx: Context) -> dict[str, Any]:
        data.setdefault("joined_at", datetime.utcnow())
        data.setdefault("is_active", True)
        data.setdefault("role", "member")
        return data


class TaskTypeAPI(AuditedEntityAPI):
    """TaskType business hooks."""


class TaskAPI(AuditedEntityAPI):
    """Task business hooks: generate task_key after create and audit."""

    async def before_create(self, data: dict[str, Any], ctx: Context) -> dict[str, Any]:
        if data.get("status") not in (None, "pending"):
            raise BadRequestError("New tasks must start in the initial pending state")
        return data

    async def validate_update(self, id: str, data: dict[str, Any], ctx: Context):
        task = await ctx.db.get(Task, id)
        if task and task.payroll_period_id:
            return {"_error": "A payroll-locked task cannot be edited."}
        return None

    async def before_update(self, record: Any, data: dict[str, Any], ctx: Context) -> dict[str, Any]:
        data = await super().before_update(record, data, ctx)
        if "status" in data and data["status"] != getattr(record, "status", None):
            raise BadRequestError(
                "Task status changes must use an authorized workflow transition"
            )
        return data

    async def after_create(self, record: Any, ctx: Context) -> None:
        await ProjectTaskService.finalize_task(record, ctx.db)
        await super().after_create(record, ctx)


class WorkflowOwnedEntityAPI(BaseEntityAPI):
    """Keep task submissions and approvals behind their transition service."""

    async def validate_create(self, data, ctx):
        return {"_error": "Use the task submission workflow to create this record."}

    async def validate_update(self, id, data, ctx):
        return {"_error": "Use the task submission workflow to change this record."}

    async def validate_delete(self, record, ctx):
        return {"_error": "Workflow-managed task records cannot be deleted directly."}


class TaskAssignmentAPI(AuditedEntityAPI):
    """TaskAssignment business hooks: set defaults and notify/audit on create."""

    async def validate_create(self, data: dict[str, Any], ctx: Context):
        task = await ctx.db.get(Task, data.get("task_id"))
        if task and task.payroll_period_id:
            return {"_error": "A payroll-locked task cannot be reassigned."}
        return None

    async def validate_update(self, id: str, data: dict[str, Any], ctx: Context):
        assignment = await ctx.db.get(TaskAssignment, id)
        task = await ctx.db.get(Task, assignment.task_id) if assignment else None
        if task and task.payroll_period_id:
            return {"_error": "A payroll-locked task assignment is immutable."}
        return None

    async def validate_delete(self, record: Any, ctx: Context):
        task = await ctx.db.get(Task, record.task_id)
        if task and task.payroll_period_id:
            return {"_error": "A payroll-locked task assignment is immutable."}
        return None

    async def before_create(self, data: dict[str, Any], ctx: Context) -> dict[str, Any]:
        data.setdefault(
            "idx",
            await ProjectTaskService.next_assignment_index(ctx.db, data.get("task_id")),
        )
        data.setdefault("assigned_by", ctx.user.id)
        data.setdefault("assigned_at", datetime.utcnow())
        data.setdefault("status", "active")
        data.setdefault("is_active", True)
        return data

    async def after_create(self, record: Any, ctx: Context) -> None:
        await ProjectTaskService.post_create_assignment(record, ctx.db, ctx.user)
        await super().after_create(record, ctx)


register_entity_api("project", ProjectAPI())
register_entity_api("project_member", ProjectMemberAPI())
register_entity_api("task_type", TaskTypeAPI())
register_entity_api("task_category", AuditedEntityAPI())
register_entity_api("task", TaskAPI())
register_entity_api("task_submission", WorkflowOwnedEntityAPI())
register_entity_api("task_approval", WorkflowOwnedEntityAPI())
register_entity_api("task_assignment", TaskAssignmentAPI())
register_entity_api("task_link", AuditedEntityAPI())
