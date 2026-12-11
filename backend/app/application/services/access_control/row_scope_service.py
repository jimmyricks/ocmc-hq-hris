"""Row scope enforcement service.

Applies `row_scope` filters to SQLAlchemy queries and single-record access checks.
The service is used by list, detail, options, tree, and child endpoints.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import and_, or_, select

from app.core.constants.permissions import (
    ROW_SCOPE_ALL,
    ROW_SCOPE_OWNER_ONLY,
    ROW_SCOPE_OWNER_OR_ASSIGNED,
    RESERVED_ROLE_OWNER,
)
from app.core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.application.services.access_control.rbac_service import (
    is_system_admin_entity,
)


class RowScopeConfigError(ValueError):
    """Raised when the configured owner field cannot be resolved on the model."""


DEFAULT_OWNER_FIELD = "created_by"


def _owner_field(model) -> str:
    return getattr(model, "__owner_field__", DEFAULT_OWNER_FIELD)


WORKSPACE_SUPERVISOR_CREATES = frozenset({
    "project",
    "project_member",
    "task",
    "task_link",
    "task_type",
    "department",
    "planner_event",
    "schedule_series",
    "workspace_resource",
    "resource_booking",
})


class RowScopeService:
    """Apply row-scope filters to queries and single-record access checks."""

    def __init__(
        self,
        db,
        rbac_service,
        workflow_repo,
        requested_workspace_id: str | None = None,
    ):
        self.db = db
        self.rbac = rbac_service
        self.workflow_repo = workflow_repo
        self.requested_workspace_id = requested_workspace_id

    async def apply_scope_to_query(
        self,
        query,
        model,
        entity: str,
        user_id: str,
        role_ids: list[str],
        role_names: list[str],
        is_superuser: bool,
    ):
        """Add row-scope WHERE clauses to a query."""
        if entity in {"user_task_rate"}:
            return query.where(False)
        if entity == "task_type":
            query = query.where(model.superseded_by.is_(None))
        if is_system_admin_entity(entity) and not self._is_system_admin(
            role_names, is_superuser
        ):
            return query.where(False)
        workspace_entity = self._is_workspace_entity(entity, model)
        query = await self._apply_workspace_scope(
            query, model, entity, user_id, role_names, is_superuser
        )
        if is_superuser or workspace_entity:
            return query

        scopes = await self.rbac.get_row_scope(role_ids, entity)
        if ROW_SCOPE_ALL in scopes:
            return query

        owner_field = _owner_field(model)
        owner_col = getattr(model, owner_field, None)
        if owner_col is None and (
            ROW_SCOPE_OWNER_ONLY in scopes or ROW_SCOPE_OWNER_OR_ASSIGNED in scopes
        ):
            raise RowScopeConfigError(
                f"Entity '{entity}' row scope uses owner field '{owner_field}' "
                f"but that column is not present on the model."
            )

        owner_condition = owner_col == user_id if owner_col is not None else None

        conditions = []
        if owner_condition is not None and ROW_SCOPE_OWNER_ONLY in scopes:
            conditions.append(owner_condition)

        if ROW_SCOPE_OWNER_OR_ASSIGNED in scopes:
            if owner_condition is not None:
                conditions.append(owner_condition)
            allowed_states = await self._get_allowed_states_for_user(
                entity, role_names, None
            )
            if allowed_states and hasattr(model, "workflow_state"):
                conditions.append(getattr(model, "workflow_state").in_(allowed_states))

        if not conditions:
            return query
        return query.where(or_(*conditions))

    async def can_access_record(
        self,
        record,
        entity: str,
        user_id: str,
        role_ids: list[str],
        role_names: list[str],
        is_superuser: bool,
    ) -> bool:
        """Check if a single record is visible to the user under row scope."""
        if entity in {"user_task_rate"}:
            return False
        if is_system_admin_entity(entity) and not self._is_system_admin(
            role_names, is_superuser
        ):
            return False
        workspace_entity = self._is_workspace_entity(entity, record.__class__)
        if workspace_entity:
            model = record.__class__
            scoped = await self._apply_workspace_scope(
                select(model.id),
                model,
                entity,
                user_id,
                role_names,
                is_superuser,
            )
            result = await self.db.execute(scoped.where(model.id == record.id))
            return result.scalar_one_or_none() is not None
        if is_superuser:
            return True

        scopes = await self.rbac.get_row_scope(role_ids, entity)
        if ROW_SCOPE_ALL in scopes:
            return True

        owner_field = _owner_field(type(record))
        owner_value = getattr(record, owner_field, None)

        if owner_value == user_id:
            return True

        if ROW_SCOPE_OWNER_OR_ASSIGNED in scopes:
            allowed_states = await self._get_allowed_states_for_user(
                entity, role_names, getattr(record, "workspace_id", None)
            )
            if allowed_states and hasattr(record, "workflow_state"):
                return getattr(record, "workflow_state") in allowed_states

        return False

    @staticmethod
    def _is_workspace_entity(entity: str, model: Any) -> bool:
        return entity in {
            "workspace",
            "workspace_membership",
            "workspace_team",
            "workspace_resource",
            "project",
            "project_member",
            "task",
            "task_assignment",
            "task_submission",
            "task_approval",
            "task_link",
            "planner_event",
            "schedule_series",
            "schedule_occurrence",
            "resource_booking",
        } or hasattr(model, "workspace_id")

    async def can_read_entity(
        self,
        entity: str,
        user_id: str,
        role_names: list[str],
        is_superuser: bool,
    ) -> bool:
        if entity in {"user_task_rate", "workspace_membership"}:
            return False
        if is_system_admin_entity(entity):
            return self._is_system_admin(role_names, is_superuser)
        return self._is_workspace_entity(entity, object())

    @staticmethod
    def _is_system_admin(role_names: list[str], is_superuser: bool) -> bool:
        from app.modules.workspaces.services import WorkspaceService

        return WorkspaceService.is_system_admin(role_names, is_superuser)

    def _project_scope_parts(self, user_id: str):
        from app.modules.project_tasks.models import (
            Project,
            ProjectMember,
            Task,
            TaskAssignment,
        )

        project_member_ids = select(ProjectMember.project_id).where(
            ProjectMember.user_id == user_id,
            ProjectMember.is_active.is_(True),
        )
        managed_member_project_ids = select(ProjectMember.project_id).where(
            ProjectMember.user_id == user_id,
            ProjectMember.role == "manager",
            ProjectMember.is_active.is_(True),
        )
        project_manager_ids = select(Project.id).where(
            or_(
                Project.id.in_(managed_member_project_ids),
                Project.manager_id == user_id,
            )
        )
        active_task_ids = (
            select(TaskAssignment.task_id)
            .join(Task, Task.id == TaskAssignment.task_id)
            .where(
                TaskAssignment.user_id == user_id,
                TaskAssignment.is_active.is_(True),
            )
        )
        assigned_project_ids = select(Task.project_id).where(
            Task.id.in_(active_task_ids)
        )
        managed_task_ids = select(Task.id).where(
            Task.project_id.in_(project_manager_ids)
        )
        member_task_ids = select(Task.id).where(
            Task.project_id.in_(project_member_ids)
        )
        visible_task_ids = select(Task.id).where(
            or_(
                Task.id.in_(active_task_ids),
                Task.id.in_(managed_task_ids),
                Task.id.in_(member_task_ids),
            )
        )
        project_condition = or_(
            Project.id.in_(project_member_ids),
            Project.id.in_(assigned_project_ids),
            Project.id.in_(project_manager_ids),
        )
        return {
            "project_member_ids": project_member_ids,
            "project_manager_ids": project_manager_ids,
            "active_task_ids": active_task_ids,
            "assigned_project_ids": assigned_project_ids,
            "managed_task_ids": managed_task_ids,
            "visible_task_ids": visible_task_ids,
            "project_condition": project_condition,
        }

    async def _apply_workspace_scope(
        self,
        query,
        model: Any,
        entity: str,
        user_id: str,
        role_names: list[str],
        is_superuser: bool,
    ):
        if not self._is_workspace_entity(entity, model):
            return query

        from app.modules.project_tasks.models import (
            Project,
            ProjectMember,
            Task,
            TaskApproval,
            TaskAssignment,
            TaskLink,
            TaskSubmission,
        )
        from app.modules.workspaces.models import (
            PlannerEvent,
            ScheduleOccurrence,
            ScheduleSeries,
            Workspace,
            WorkspaceMembership,
        )
        from app.modules.workspaces.services import WorkspaceService

        if WorkspaceService.is_system_admin(role_names, is_superuser):
            return query

        scope = self._project_scope_parts(user_id)
        visible_projects = select(Project.id).where(scope["project_condition"])

        if entity == "workspace":
            return query.where(Workspace.is_active.is_(True))
        if entity == "workspace_membership":
            return query.where(WorkspaceMembership.user_id == user_id)
        if entity == "project":
            return query.where(scope["project_condition"])
        if entity == "project_member":
            return query.where(
                ProjectMember.project_id.in_(visible_projects),
                or_(
                    ProjectMember.user_id == user_id,
                    ProjectMember.project_id.in_(scope["project_manager_ids"]),
                ),
            )
        if entity == "task":
            return query.where(Task.id.in_(scope["visible_task_ids"]))
        if entity == "task_assignment":
            return query.where(
                or_(
                    and_(
                        TaskAssignment.task_id.in_(scope["active_task_ids"]),
                        TaskAssignment.user_id == user_id,
                    ),
                    TaskAssignment.task_id.in_(scope["managed_task_ids"]),
                )
            )
        if entity == "task_submission":
            assignment_ids = select(TaskAssignment.id).where(
                or_(
                    TaskAssignment.user_id == user_id,
                    TaskAssignment.task_id.in_(scope["managed_task_ids"]),
                )
            )
            return query.where(TaskSubmission.task_assignment_id.in_(assignment_ids))
        if entity == "task_approval":
            assignment_ids = select(TaskAssignment.id).where(
                or_(
                    TaskAssignment.user_id == user_id,
                    TaskAssignment.task_id.in_(scope["managed_task_ids"]),
                )
            )
            submission_ids = select(TaskSubmission.id).where(
                TaskSubmission.task_assignment_id.in_(assignment_ids)
            )
            return query.where(TaskApproval.task_submission_id.in_(submission_ids))
        if entity == "task_link":
            return query.where(TaskLink.task_id.in_(scope["visible_task_ids"]))
        if entity == "planner_event":
            return query.where(
                or_(
                    PlannerEvent.project_id.is_(None),
                    PlannerEvent.project_id.in_(visible_projects),
                )
            )
        if entity == "schedule_series":
            return query.where(
                or_(
                    ScheduleSeries.project_id.is_(None),
                    ScheduleSeries.project_id.in_(visible_projects),
                )
            )
        if entity == "schedule_occurrence":
            series_ids = select(ScheduleSeries.id).where(
                or_(
                    ScheduleSeries.project_id.is_(None),
                    ScheduleSeries.project_id.in_(visible_projects),
                )
            )
            return query.where(ScheduleOccurrence.series_id.in_(series_ids))

        # Departments, teams, resources, and resource bookings are shared operational
        # reference data. They are no longer hidden per user because users are not
        # assigned to departments.
        return query

    async def _validate_workspace_links(
        self,
        entity: str,
        workspace_id: str | None,
        data: dict[str, Any],
        record: Any = None,
    ) -> None:
        from app.modules.project_tasks.models import Project
        from app.modules.workspaces.models import (
            PlannerEvent,
            ScheduleOccurrence,
            ScheduleSeries,
            WorkspaceResource,
            WorkspaceTeam,
        )

        def value(name: str) -> Any:
            if name in data:
                return data[name]
            return getattr(record, name, None) if record is not None else None

        team_id = value("team_id")
        if team_id:
            team = await self.db.get(WorkspaceTeam, team_id)
            if not team or team.workspace_id != workspace_id:
                raise BadRequestError("Team must belong to the selected department")

        project_id = value("project_id")
        if project_id:
            project = await self.db.get(Project, project_id)
            if not project or project.workspace_id != workspace_id:
                raise BadRequestError("Project must belong to the selected department")

        if entity == "resource_booking":
            resource = await self.db.get(WorkspaceResource, value("resource_id"))
            if not resource or resource.workspace_id != workspace_id:
                raise BadRequestError("Resource must belong to the selected department")

            event_id = value("event_id")
            if event_id:
                event = await self.db.get(PlannerEvent, event_id)
                if not event or event.workspace_id != workspace_id:
                    raise BadRequestError("Event must belong to the selected department")

            occurrence_id = value("occurrence_id")
            if occurrence_id:
                occurrence = await self.db.get(ScheduleOccurrence, occurrence_id)
                series = (
                    await self.db.get(ScheduleSeries, occurrence.series_id)
                    if occurrence
                    else None
                )
                if not series or series.workspace_id != workspace_id:
                    raise BadRequestError(
                        "Schedule occurrence must belong to the selected department"
                    )

    async def _validate_department(self, workspace_id: str | None) -> None:
        if not workspace_id:
            return
        from app.modules.workspaces.models import Workspace

        workspace = await self.db.get(Workspace, workspace_id)
        if not workspace or not workspace.is_active:
            raise NotFoundError("Department", workspace_id)

    def _can_manage_globally(self, user: Any) -> bool:
        from app.modules.workspaces.services import WorkspaceService

        return WorkspaceService.is_system_admin(
            user.roles, user.is_superuser
        ) or WorkspaceService.is_supervisor(user.roles)

    async def _manages_project(self, project_id: str | None, user_id: str) -> bool:
        if not project_id:
            return False
        from app.modules.project_tasks.models import Project, ProjectMember

        project = await self.db.get(Project, project_id)
        if project and project.manager_id == user_id:
            return True
        return bool(
            await self.db.scalar(
                select(ProjectMember.id).where(
                    ProjectMember.project_id == project_id,
                    ProjectMember.user_id == user_id,
                    ProjectMember.role == "manager",
                    ProjectMember.is_active.is_(True),
                )
            )
        )

    async def _is_project_member(self, project_id: str | None, user_id: str) -> bool:
        if not project_id:
            return False
        from app.modules.project_tasks.models import ProjectMember

        return bool(
            await self.db.scalar(
                select(ProjectMember.id).where(
                    ProjectMember.project_id == project_id,
                    ProjectMember.user_id == user_id,
                    ProjectMember.is_active.is_(True),
                )
            )
        )

    async def can_create_as_workspace_supervisor(self, entity: str, data: dict[str, Any], user: Any) -> bool:
        return entity in WORKSPACE_SUPERVISOR_CREATES and self._can_manage_globally(user)

    async def prepare_create_data(
        self,
        entity: str,
        data: dict[str, Any],
        user: Any,
    ) -> dict[str, Any]:
        """Validate department links and project membership for tenant-owned creates."""
        if entity == "user_task_rate":
            raise ForbiddenError(
                "Employee rates must be managed through the payroll rates API"
            )
        tenant_root_entities = {
            "planner_event",
            "schedule_series",
            "workspace_resource",
            "workspace_team",
            "resource_booking",
        }
        if entity in {"task_assignment", "task_submission", "task_approval"}:
            raise ForbiddenError("Use the task workflow endpoint for this record")
        if entity not in tenant_root_entities | {"project", "task", "project_member", "task_link"}:
            return data

        from app.core.framework.models.auth import User
        from app.modules.project_tasks.models import Project, ProjectMember, TaskType

        can_manage_globally = self._can_manage_globally(user)

        if entity == "project":
            if not can_manage_globally:
                raise ForbiddenError("Only supervisors can create projects")
            target_workspace_id = data.get("workspace_id") or None
            await self._validate_department(target_workspace_id)
            data["workspace_id"] = target_workspace_id
            if data.get("is_continuous") is None:
                data["is_continuous"] = False
            await self._validate_workspace_links(entity, target_workspace_id, data)
            if data.get("is_continuous"):
                data["end_date"] = None
            manager_id = data.get("manager_id")
            manager = await self.db.get(User, manager_id) if manager_id else None
            if manager_id and (not manager or not manager.is_active):
                raise BadRequestError("Project manager must be an active user")
            return data

        if entity in tenant_root_entities:
            if not can_manage_globally:
                raise ForbiddenError("Only supervisors can create this record")
            target_workspace_id = data.get("workspace_id") or None
            await self._validate_department(target_workspace_id)
            data["workspace_id"] = target_workspace_id
            await self._validate_workspace_links(entity, target_workspace_id, data)
            return data

        if entity == "task":
            project = await self.db.get(Project, data.get("project_id"))
            if not project:
                raise NotFoundError("Project", data.get("project_id"))
            if not can_manage_globally and not await self._is_project_member(project.id, user.id):
                raise ForbiddenError("Project membership is required to create tasks")
            task_type = await self.db.get(TaskType, data.get("task_type_id"))
            if not task_type:
                raise BadRequestError("Task type must exist")
            if data.get("workspace_id") not in (None, project.workspace_id):
                raise BadRequestError("Task department is derived from its project")
            data["workspace_id"] = project.workspace_id
            return data

        if entity == "project_member":
            project = await self.db.get(Project, data.get("project_id"))
            if not project:
                raise NotFoundError("Project", data.get("project_id"))
            member = await self.db.get(User, data.get("user_id"))
            if not member or not member.is_active:
                raise NotFoundError("Active user", data.get("user_id"))
            if not can_manage_globally:
                raise ForbiddenError("Only supervisors can manage project membership")
            existing = await self.db.scalar(
                select(ProjectMember.id).where(
                    ProjectMember.project_id == project.id,
                    ProjectMember.user_id == member.id,
                    ProjectMember.is_active.is_(True),
                )
            )
            if existing:
                raise BadRequestError("User is already an active project member")
            return data

        if entity == "task_link":
            from app.modules.project_tasks.models import Task

            task = await self.db.get(Task, data.get("task_id"))
            if not task:
                raise NotFoundError("Task", data.get("task_id"))
            project = await self.db.get(Project, task.project_id)
            if not project:
                raise NotFoundError("Project", task.project_id)
            if not can_manage_globally and not await self._is_project_member(project.id, user.id):
                raise ForbiddenError("You cannot add links to this task")
        return data

    async def authorize_workflow_transition(
        self,
        entity: str,
        record: Any,
        user: Any,
    ) -> None:
        """Authorize a state-only transition.

        Record visibility is checked before this method runs; workflow transition
        roles are validated by the workflow repository. Department membership no
        longer adds a second restriction.
        """
        if not self._is_workspace_entity(entity, record.__class__):
            await self.authorize_record_write(entity, record, {}, user)

    async def authorize_record_write(
        self,
        entity: str,
        record: Any,
        data: dict[str, Any],
        user: Any,
    ) -> None:
        if entity == "user_task_rate":
            raise ForbiddenError(
                "Employee rates must be managed through the payroll rates API"
            )
        if not self._is_workspace_entity(entity, record.__class__):
            return
        if entity in {"task_assignment", "task_submission", "task_approval"}:
            raise ForbiddenError("Use the task workflow endpoint for this record")

        from app.core.framework.models.auth import User
        from app.modules.project_tasks.models import (
            Project,
            Task,
            TaskLink,
            TaskType,
        )

        can_manage_globally = self._can_manage_globally(user)
        workspace_id = getattr(record, "workspace_id", None)
        project = None
        if entity in {"task", "project_member", "task_link"}:
            if isinstance(record, TaskLink):
                task = await self.db.get(Task, data.get("task_id", record.task_id))
                project = await self.db.get(Project, task.project_id) if task else None
            else:
                project = await self.db.get(
                    Project, data.get("project_id", record.project_id)
                )
            workspace_id = project.workspace_id if project else None

        if entity == "project":
            requested_workspace = data.get("workspace_id", workspace_id)
            await self._validate_department(requested_workspace)
            if requested_workspace != workspace_id:
                data["workspace_id"] = requested_workspace
                workspace_id = requested_workspace
        elif entity not in {"task", "project_member", "task_link"}:
            requested_workspace = data.get("workspace_id", workspace_id)
            if requested_workspace != workspace_id:
                raise ForbiddenError("Department ownership cannot be changed directly")

        if entity in {
            "project",
            "planner_event",
            "schedule_series",
            "workspace_resource",
            "workspace_team",
            "resource_booking",
        }:
            await self._validate_workspace_links(entity, workspace_id, data, record=record)

        if entity == "project":
            if "is_continuous" in data and data["is_continuous"] is None:
                raise BadRequestError("Project continuity must be set to true or false")
            if data.get("is_continuous", record.is_continuous):
                data["end_date"] = None
            manager_id = data.get("manager_id", record.manager_id)
            manager = await self.db.get(User, manager_id) if manager_id else None
            if manager_id and (not manager or not manager.is_active):
                raise BadRequestError("Project manager must be an active user")
        elif entity == "task":
            if not project or project.workspace_id != record.workspace_id:
                raise ForbiddenError("Tasks cannot be moved between projects or departments")
            if data.get("workspace_id", record.workspace_id) != project.workspace_id:
                raise BadRequestError("Task department must match its project")
            task_type_id = data.get("task_type_id", record.task_type_id)
            task_type = await self.db.get(TaskType, task_type_id) if task_type_id else None
            if not task_type:
                raise BadRequestError("Task type must exist")
        elif entity == "project_member":
            member_id = data.get("user_id", record.user_id)
            member = await self.db.get(User, member_id)
            if not project or not member or (
                data.get("is_active", record.is_active)
                and not member.is_active
            ):
                raise BadRequestError("Active project members must be active users")
        elif entity == "task_link" and not project:
            raise ForbiddenError("You cannot modify links on this task")

        if can_manage_globally:
            return
        if entity in {"project", "task", "project_member"} and await self._manages_project(
            project.id if project else getattr(record, "id", None), user.id
        ):
            return
        if entity == "task_link" and await self._is_project_member(
            project.id if project else None, user.id
        ):
            return
        raise ForbiddenError("Only supervisors or project managers can modify this record")

    def authorize_collection_action(self, entity: str, user: Any) -> None:
        if entity == "user_task_rate":
            raise ForbiddenError(
                "Employee rates must be managed through the payroll rates API"
            )
        if not self._is_workspace_entity(entity, object()):
            return
        if not self._can_manage_globally(user):
            raise ForbiddenError("Bulk actions are not available for department records")

    async def authorize_create_data(
        self, entity: str, data: dict[str, Any], user: Any
    ) -> dict[str, Any]:
        return await self.prepare_create_data(entity, data, user)

    async def _get_allowed_states_for_user(
        self,
        entity: str,
        role_names: list[str],
        workspace_id: str | None = None,
    ) -> set[str]:
        """Return states that have an outgoing transition allowed for any of the user's roles.

        The pseudo-role "Owner" is ignored because the ``created_by = :user_id`` check
        already covers record ownership.
        """
        workflow = await self.workflow_repo.get_workflow(
            entity, workspace_id=workspace_id
        )
        if not workflow:
            return set()

        transitions = []
        seen = set()
        for state_link in workflow.state_links:
            for transition in state_link.outgoing_transitions:
                if transition.id not in seen:
                    transitions.append(transition)
                    seen.add(transition.id)

        user_roles = set(role_names)
        owner_aliases = {RESERVED_ROLE_OWNER, "Owner"}
        allowed_states = set()
        for transition in transitions:
            allowed = set(transition.get_allowed_roles())
            # The owner pseudo-role is handled by the `created_by = :user_id` clause,
            # so it should not add states for non-owners.
            allowed -= owner_aliases
            if user_roles.intersection(allowed):
                allowed_states.add(transition.from_state_link.state.slug)
        return allowed_states
