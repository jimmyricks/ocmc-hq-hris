"""Narrow assistant adapters that reuse existing authenticated API handlers."""
from __future__ import annotations

import json
from typing import Any

from fastapi import BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import APIException
from app.application.services.access_control.rbac_service import RBACAppService
from app.application.services.access_control.row_scope_service import RowScopeService
from app.application.services.assistant_service import ToolExecutionError
from app.application.services.documents.naming_service import NamingAppService
from app.application.services.workflows.workflow_service import WorkflowAppService
from app.core.security import CurrentUser


def _unpack_result(result: Any) -> Any:
    if isinstance(result, JSONResponse):
        payload = json.loads(result.body)
        if result.status_code >= 400 or payload.get("status") == "error":
            raise ToolExecutionError(
                payload.get("message") or payload.get("detail") or "The operation was rejected."
            )
        return payload.get("data", payload)
    if hasattr(result, "model_dump"):
        payload = result.model_dump(mode="json")
        if payload.get("status") == "error":
            raise ToolExecutionError(payload.get("message") or "The operation was rejected.")
        return payload.get("data", payload)
    if isinstance(result, dict) and result.get("status") == "error":
        raise ToolExecutionError(result.get("message") or "The operation was rejected.")
    return result


class AssistantToolGateway:
    """Pass authenticated request context into existing API route implementations."""

    def __init__(
        self,
        *,
        db: AsyncSession,
        current_user: CurrentUser,
        authorization: str | None,
        workspace_id: str | None,
        rbac: RBACAppService,
        row_scope: RowScopeService,
        workflow_service: WorkflowAppService,
        naming_service: NamingAppService,
        background_tasks: BackgroundTasks,
    ):
        self.db = db
        self.current_user = current_user
        self.authorization = authorization
        self.workspace_id = workspace_id
        self.rbac = rbac
        self.row_scope = row_scope
        self.workflow_service = workflow_service
        self.naming_service = naming_service
        self.background_tasks = background_tasks

    async def execute(self, name: str, args: dict[str, Any]) -> Any:
        try:
            return await self._execute(name, args)
        except HTTPException as exc:
            detail = exc.detail if isinstance(exc.detail, str) else "The operation was rejected."
            raise ToolExecutionError(detail) from exc
        except APIException as exc:
            raise ToolExecutionError(exc.message) from exc

    async def describe_pending_action(
        self, tool_name: str, arguments: dict[str, Any]
    ) -> str:
        """Resolve IDs in a proposed write into a readable confirmation label."""
        from app.core.framework.models.auth import User
        from app.modules.project_tasks.models import (
            Project,
            Task,
            TaskAssignment,
            TaskSubmission,
            TaskType,
        )

        resolved: dict[str, str] = {}

        async def user_label(user_id: str | None) -> str | None:
            if not user_id:
                return None
            user = await self.db.get(User, user_id)
            return (user.full_name or user.username) if user else None

        async def project_label(project_id: str | None) -> str | None:
            if not project_id:
                return None
            project = await self.db.get(Project, project_id)
            return project.name if project else None

        async def task_label(task_id: str | None) -> str | None:
            if not task_id:
                return None
            task = await self.db.get(Task, task_id)
            return task.title if task else None

        async def assignment_label(
            assignment_id: str | None,
        ) -> tuple[str | None, str | None]:
            if not assignment_id:
                return None, None
            assignment = await self.db.get(TaskAssignment, assignment_id)
            if assignment is None:
                return None, None
            return (
                await task_label(assignment.task_id),
                await user_label(assignment.user_id),
            )

        if "project" in tool_name:
            name = await project_label(arguments.get("project_id") or arguments.get("id"))
            if name:
                resolved["project_id"] = name
                resolved["id"] = name
        if tool_name in {"create_task", "update_task", "delete_task"}:
            name = await task_label(arguments.get("task_id") or arguments.get("id"))
            if name:
                resolved["task_id"] = name
                resolved["id"] = name
            project_name = await project_label(arguments.get("project_id"))
            if project_name:
                resolved["project_id"] = project_name
            task_type_id = arguments.get("task_type_id")
            if task_type_id:
                task_type = await self.db.get(TaskType, task_type_id)
                if task_type is not None:
                    resolved["task_type_id"] = task_type.name
        if tool_name == "assign_task":
            name = await task_label(arguments.get("task_id"))
            if name:
                resolved["task_id"] = name
            person = await user_label(arguments.get("user_id"))
            if person:
                resolved["user_id"] = person
        if tool_name == "submit_task":
            title, assignee = await assignment_label(
                arguments.get("task_assignment_id")
            )
            if title:
                resolved["task_assignment_id"] = title
                resolved["task_id"] = title
            if assignee:
                resolved["assignee"] = assignee
        if tool_name == "review_submission":
            submission_id = arguments.get("submission_id")
            submission = (
                await self.db.get(TaskSubmission, submission_id)
                if submission_id
                else None
            )
            if submission is not None:
                title, assignee = await assignment_label(
                    submission.task_assignment_id
                )
                if title:
                    resolved["submission_id"] = title
                    resolved["task_id"] = title
                if assignee:
                    resolved["assignee"] = assignee
        for key in ("manager_id", "user_id"):
            if key not in resolved and arguments.get(key):
                name = await user_label(arguments.get(key))
                if name:
                    resolved[key] = name

        entity = "project" if "project" in tool_name else "task"
        if tool_name.startswith(("update_", "delete_")):
            display = (
                resolved.get("id")
                or resolved.get("task_id")
                or arguments.get("name")
                or arguments.get("title")
            )
        else:
            display = (
                arguments.get("name")
                or arguments.get("title")
                or resolved.get("id")
                or resolved.get("task_id")
                or resolved.get("submission_id")
                or resolved.get("task_assignment_id")
            )
        record = f"'{display}'" if display else "the selected record"

        if tool_name == "assign_task":
            label = (
                f"Assign task {record} to "
                f"{resolved.get('user_id') or 'the selected user'}"
            )
        elif tool_name == "submit_task":
            label = f"Submit work for {record}"
            if resolved.get("assignee"):
                label += f" ({resolved['assignee']})"
        elif tool_name == "review_submission":
            label = f"Mark submission {record} as {arguments.get('decision')}"
            if resolved.get("assignee"):
                label += f" for {resolved['assignee']}"
        elif tool_name.startswith("create_"):
            label = f"Create {entity} {record}"
        elif tool_name.startswith("update_"):
            label = f"Update {entity} {record}"
        elif tool_name.startswith("delete_"):
            label = f"Delete {entity} {record} (cannot be undone)"
        else:
            label = f"Perform the requested {entity} change"

        id_keys = {
            "project_id",
            "task_id",
            "task_type_id",
            "user_id",
            "manager_id",
            "task_assignment_id",
            "submission_id",
            "previous_submission_id",
            "workspace_id",
        }
        detail_labels = {
            "manager_id": "manager",
            "user_id": "user",
            "project_id": "project",
            "task_type_id": "task type",
            "task_id": "task",
            "task_assignment_id": "assignment",
            "submission_id": "submission",
            "previous_submission_id": "previous submission",
        }
        headline_keys = {
            "assign_task": {"task_id", "user_id"},
            "submit_task": {"task_assignment_id"},
            "review_submission": {"submission_id", "decision"},
        }.get(tool_name, set())
        skip_keys = {
            "id",
            "content",
            "external_link",
            "description",
            "decision",
            *headline_keys,
        }
        if tool_name.startswith("create_"):
            skip_keys |= {"name", "title"}

        details = []
        for key, value in arguments.items():
            if key in skip_keys or value is None:
                continue
            if key in id_keys:
                display_value = resolved.get(key)
                if not display_value:
                    continue
                details.append(
                    f"{detail_labels.get(key, key.replace('_', ' '))}: {display_value}"
                )
            else:
                text = str(value)
                if len(text) > 120:
                    text = text[:117] + "..."
                details.append(f"{key.replace('_', ' ')}: {text}")
        if details:
            label += f" ({', '.join(details)})"
        return label

    async def _execute(self, name: str, args: dict[str, Any]) -> Any:
        from app.api.app.project_tasks import (
            AssignTaskRequest,
            CreateApprovalRequest,
            CreateSubmissionRequest,
            CreateTaskRequest,
            _check_submission_reviewer,
            approve_submission,
            assign_task,
            create_submission,
            create_task,
            list_my_tasks,
            list_task_assignments,
        )
        from app.api.app.workspaces import list_project_user_directory
        from app.core.exceptions import ForbiddenError
        from app.core.framework.models.auth import User
        from app.modules.project_tasks.models import (
            Project,
            Task,
            TaskAssignment,
            TaskSubmission,
            TaskType,
        )
        from app.api.entries.entity_crud import (
            CreateEntityRequest,
            UpdateEntityRequest,
            create_entity,
            delete_entity,
            update_entity,
        )
        from app.api.entries.entity_list import get_entity_detail, get_entity_list

        if name == "list_projects":
            result = await get_entity_list(
                entity="project",
                page=1,
                page_size=args.get("limit", 10),
                sort_field=None,
                sort_order="desc",
                filter_field="name" if args.get("query") else None,
                filter_value=args.get("query"),
                filters=None,
                enrich_links=False,
                fields="smart",
                authorization=self.authorization,
                db=self.db,
                rbac=self.rbac,
                row_scope_service=self.row_scope,
            )
            return _unpack_result(result)

        if name == "list_tasks":
            filters = []
            if args.get("project_id"):
                filters.append(
                    {"field": "project_id", "op": "eq", "value": args["project_id"]}
                )
            if args.get("query"):
                filters.append(
                    {"field": "title", "op": "like", "value": args["query"]}
                )
            result = await get_entity_list(
                entity="task",
                page=1,
                page_size=args.get("limit", 10),
                sort_field=None,
                sort_order="desc",
                filter_field=None,
                filter_value=None,
                filters=json.dumps(filters) if filters else None,
                enrich_links=False,
                fields="smart",
                authorization=self.authorization,
                db=self.db,
                rbac=self.rbac,
                row_scope_service=self.row_scope,
            )
            return _unpack_result(result)

        if name == "list_my_tasks":
            result = await list_my_tasks(
                status=args.get("status", "active"),
                project_id=args.get("project_id"),
                assignee_id=None,
                state=args.get("state"),
                search=args.get("query"),
                page=1,
                page_size=args.get("limit", 10),
                current_user=self.current_user,
                db=self.db,
                row_scope_service=self.row_scope,
            )
            return _unpack_result(result)

        if name == "list_task_assignments":
            result = await list_task_assignments(
                task_id=args["task_id"],
                current_user=self.current_user,
                db=self.db,
                rbac=self.rbac,
                row_scope_service=self.row_scope,
                page=1,
                page_size=50,
            )
            return _unpack_result(result)

        if name == "list_pending_reviews":
            requested_limit = min(max(int(args.get("limit") or 10), 1), 50)
            query = (
                select(
                    TaskSubmission,
                    TaskAssignment,
                    Task,
                    Project,
                    TaskType,
                    User,
                )
                .join(TaskAssignment, TaskSubmission.task_assignment_id == TaskAssignment.id)
                .join(Task, TaskAssignment.task_id == Task.id)
                .join(Project, Task.project_id == Project.id)
                .join(TaskType, Task.task_type_id == TaskType.id)
                .join(User, TaskAssignment.user_id == User.id)
                .where(
                    TaskSubmission.status.in_(["submitted", "under_review"]),
                    TaskAssignment.is_active.is_(True),
                )
                .order_by(TaskSubmission.submitted_at.desc())
                .limit(min(requested_limit * 5, 100))
            )
            if args.get("project_id"):
                query = query.where(Project.id == args["project_id"])
            if args.get("query"):
                term = f"%{args['query'].strip()}%"
                query = query.where(Task.title.ilike(term) | User.full_name.ilike(term))
            if self.workspace_id and self.workspace_id != "all":
                query = query.where(Project.workspace_id == self.workspace_id)

            reviews = []
            for submission, _assignment, task, project, task_type, assignee in (
                await self.db.execute(query)
            ).all():
                try:
                    await _check_submission_reviewer(
                        self.current_user,
                        self.rbac,
                        self.db,
                        project,
                        self.workspace_id,
                    )
                except ForbiddenError:
                    continue
                reviews.append(
                    {
                        "submission_id": submission.id,
                        "task_id": task.id,
                        "task_title": task.title,
                        "project_id": project.id,
                        "project_name": project.name,
                        "assignee_id": assignee.id,
                        "assignee_name": assignee.full_name or assignee.username,
                        "submission_mode": task_type.submission_mode or "link",
                        "version": submission.version,
                        "status": submission.status,
                        "submitted_at": submission.submitted_at.isoformat()
                        if submission.submitted_at
                        else None,
                        "notes": (submission.notes or "")[:1000] or None,
                        "external_link": submission.external_link,
                        "content": (submission.content or "")[:2000] or None,
                    }
                )
            return reviews[:requested_limit]

        if name in {"get_project", "get_task"}:
            result = await get_entity_detail(
                entity="project" if name == "get_project" else "task",
                id=args["id"],
                authorization=self.authorization,
                db=self.db,
                rbac=self.rbac,
                row_scope_service=self.row_scope,
            )
            return _unpack_result(result)

        if name == "find_project_members":
            result = await list_project_user_directory(
                current_user=self.current_user,
                db=self.db,
                workspace_id=self.workspace_id,
                search=args["search"],
                project_id=args["project_id"],
                page=1,
                page_size=20,
            )
            candidates = _unpack_result(result)
            if isinstance(candidates, dict):
                candidates = candidates.get("data", [])
            if isinstance(candidates, list):
                return [
                    {
                        "id": candidate.get("id"),
                        "name": candidate.get("full_name") or candidate.get("username"),
                        "username": candidate.get("username"),
                    }
                    for candidate in candidates
                ]
            return candidates

        if name == "find_users":
            from app.api.app.workspaces import list_project_user_directory

            result = await list_project_user_directory(
                current_user=self.current_user,
                db=self.db,
                workspace_id=self.workspace_id,
                search=args["search"],
                project_id=None,
                page=1,
                page_size=args.get("limit", 10),
            )
            candidates = _unpack_result(result)
            if isinstance(candidates, dict):
                candidates = candidates.get("data", [])
            if isinstance(candidates, list):
                return [
                    {
                        "id": candidate.get("id"),
                        "name": candidate.get("full_name") or candidate.get("username"),
                        "username": candidate.get("username"),
                        "email": candidate.get("email"),
                    }
                    for candidate in candidates
                ]
            return candidates

        if name == "find_task_types":
            result = await get_entity_list(
                entity="task_type",
                page=1,
                page_size=args.get("limit", 10),
                sort_field=None,
                sort_order="asc",
                filter_field="name" if args.get("query") else None,
                filter_value=args.get("query"),
                filters=None,
                enrich_links=False,
                fields="smart",
                authorization=self.authorization,
                db=self.db,
                rbac=self.rbac,
                row_scope_service=self.row_scope,
            )
            return _unpack_result(result)

        if name in {"create_project", "update_project", "delete_project"}:
            if name == "create_project":
                data = dict(args)
                data.setdefault("manager_id", self.current_user.id)
                result = await create_entity(
                    entity="project",
                    request=CreateEntityRequest(data=data),
                    authorization=self.authorization,
                    db=self.db,
                    rbac=self.rbac,
                    row_scope_service=self.row_scope,
                    workflow_service=self.workflow_service,
                    naming_service=self.naming_service,
                )
            elif name == "update_project":
                result = await update_entity(
                    entity="project",
                    id=args["id"],
                    request=UpdateEntityRequest(
                        data={key: value for key, value in args.items() if key != "id"}
                    ),
                    authorization=self.authorization,
                    db=self.db,
                    rbac=self.rbac,
                    row_scope_service=self.row_scope,
                    workflow_service=self.workflow_service,
                    naming_service=self.naming_service,
                )
            else:
                result = await delete_entity(
                    entity="project",
                    id=args["id"],
                    authorization=self.authorization,
                    db=self.db,
                    rbac=self.rbac,
                    row_scope_service=self.row_scope,
                )
                _unpack_result(result)
                return {"id": args["id"], "deleted": True}
            return _unpack_result(result)

        if name in {"create_task", "update_task", "delete_task"}:
            if name == "create_task":
                result = await create_task(
                    payload=CreateTaskRequest(**args),
                    current_user=self.current_user,
                    db=self.db,
                    rbac=self.rbac,
                    workspace_id=self.workspace_id,
                )
            elif name == "update_task":
                result = await update_entity(
                    entity="task",
                    id=args["id"],
                    request=UpdateEntityRequest(
                        data={key: value for key, value in args.items() if key != "id"}
                    ),
                    authorization=self.authorization,
                    db=self.db,
                    rbac=self.rbac,
                    row_scope_service=self.row_scope,
                    workflow_service=self.workflow_service,
                    naming_service=self.naming_service,
                )
            else:
                result = await delete_entity(
                    entity="task",
                    id=args["id"],
                    authorization=self.authorization,
                    db=self.db,
                    rbac=self.rbac,
                    row_scope_service=self.row_scope,
                )
                _unpack_result(result)
                return {"id": args["id"], "deleted": True}
            return _unpack_result(result)

        if name == "submit_task":
            result = await create_submission(
                payload=CreateSubmissionRequest(**args),
                current_user=self.current_user,
                db=self.db,
                rbac=self.rbac,
                row_scope_service=self.row_scope,
            )
            return _unpack_result(result)

        if name == "review_submission":
            result = await approve_submission(
                submission_id=args["submission_id"],
                payload=CreateApprovalRequest(
                    decision=args["decision"],
                    remarks=args.get("remarks"),
                ),
                current_user=self.current_user,
                db=self.db,
                rbac=self.rbac,
                workspace_id=self.workspace_id,
            )
            return _unpack_result(result)

        if name == "assign_task":
            result = await assign_task(
                task_id=args["task_id"],
                payload=AssignTaskRequest(user_id=args["user_id"]),
                background_tasks=self.background_tasks,
                current_user=self.current_user,
                db=self.db,
                rbac=self.rbac,
                workspace_id=self.workspace_id,
            )
            return _unpack_result(result)

        raise ToolExecutionError("That assistant operation is not available.")
