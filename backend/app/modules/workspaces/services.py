from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.roles import RoleCode
from app.core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.core.framework.models.auth import User
from app.core.serialization import record_to_dict
from app.modules.collaboration_audit.services import AuditLogService
from app.modules.workspaces.models import Workspace, WorkspaceMembership, WorkspaceTeam


WORKSPACE_DEFAULTS = (
    {
        "id": "workspace-one-heart",
        "name": "One Heart Creative Studio",
        "slug": "one-heart-creative-studio",
        "color": "#d946ef",
    },
    {
        "id": "workspace-fourth-street",
        "name": "4th Street Recording Studio",
        "slug": "fourth-street-recording-studio",
        "color": "#0ea5e9",
    },
    {
        "id": "workspace-oc-clothing",
        "name": "OC Clothing",
        "slug": "oc-clothing",
        "color": "#22c55e",
    },
    {
        "id": "workspace-bahandi",
        "name": "Bahandi Entertainment",
        "slug": "bahandi-entertainment",
        "color": "#f97316",
    },
)

ADMIN_ROLES = {RoleCode.ADMINISTRATOR}
HR_ROLES = {RoleCode.HR}
SUPERVISOR_ROLES = {RoleCode.PROJECT_MANAGER}


@dataclass(frozen=True)
class WorkspaceContext:
    workspace_ids: tuple[str, ...]
    active_workspace_id: str | None
    is_global: bool = False


class WorkspaceService:
    @staticmethod
    def is_system_admin(roles: list[str], is_superuser: bool) -> bool:
        return is_superuser or bool(ADMIN_ROLES.intersection(roles or []))

    @staticmethod
    def is_admin(roles: list[str], is_superuser: bool) -> bool:
        return WorkspaceService.is_system_admin(roles, is_superuser)

    @staticmethod
    def is_hr(roles: list[str]) -> bool:
        return bool(HR_ROLES.intersection(roles or []))

    @staticmethod
    def is_supervisor(roles: list[str]) -> bool:
        return bool(SUPERVISOR_ROLES.intersection(roles or []))

    @staticmethod
    def is_payroll_admin(roles: list[str], is_superuser: bool) -> bool:
        return WorkspaceService.is_system_admin(roles, is_superuser) or WorkspaceService.is_hr(
            roles
        )

    @staticmethod
    def is_payroll_viewer(roles: list[str], is_superuser: bool) -> bool:
        """Roles that may read payroll periods, runs, and pay profiles.

        Supervisors review task inclusion and maintain employee pay profiles,
        so they get read access to the payroll surface. Mutations stay gated
        by ``is_payroll_admin`` or the per-task supervisor scope check.
        """
        return WorkspaceService.is_payroll_admin(
            roles, is_superuser
        ) or WorkspaceService.is_supervisor(roles)

    @staticmethod
    def can_manage_pay_profiles(roles: list[str], is_superuser: bool) -> bool:
        """Roles that may edit employee pay types, base rates, and task rates."""
        return WorkspaceService.is_payroll_viewer(roles, is_superuser)

    @staticmethod
    async def seed_defaults(db: AsyncSession) -> None:
        for data in WORKSPACE_DEFAULTS:
            workspace = await db.scalar(
                select(Workspace).where(
                    or_(Workspace.id == data["id"], Workspace.slug == data["slug"])
                )
            )
            if workspace is None:
                db.add(Workspace(**data, timezone="UTC", is_active=True))
            else:
                workspace.name = data["name"]
                workspace.slug = data["slug"]
                workspace.color = data["color"]
                workspace.is_active = True
        await db.flush()

        bahandi = await db.scalar(
            select(Workspace).where(Workspace.slug == "bahandi-entertainment")
        )
        if bahandi:
            for name, slug in (
                ("Social Media Management", "social-media-management"),
                ("Artist Management", "artist-management"),
            ):
                team = await db.scalar(
                    select(WorkspaceTeam).where(
                        WorkspaceTeam.workspace_id == bahandi.id,
                        WorkspaceTeam.slug == slug,
                    )
                )
                if team is None:
                    db.add(
                        WorkspaceTeam(
                            id=f"bahandi-{slug}",
                            workspace_id=bahandi.id,
                            name=name,
                            slug=slug,
                        )
                    )
        await db.commit()

    @staticmethod
    async def resolve_context(
        db: AsyncSession,
        user_id: str,
        roles: list[str],
        is_superuser: bool,
        requested_workspace_id: str | None = None,
    ) -> WorkspaceContext:
        """Return the global department context.

        Workspace switching has been retired. The requested workspace argument is
        accepted for backwards compatibility with older clients, but it no longer
        narrows access or selects an active workspace.
        """
        workspace_ids = tuple(
            (
                await db.scalars(
                    select(Workspace.id)
                    .where(Workspace.is_active.is_(True))
                    .order_by(Workspace.name)
                )
            ).all()
        )
        return WorkspaceContext(workspace_ids, None, is_global=True)

    @staticmethod
    async def visible_workspaces(
        db: AsyncSession,
        user_id: str,
        roles: list[str],
        is_superuser: bool,
    ) -> list[Workspace]:
        result = await db.execute(
            select(Workspace).where(Workspace.is_active.is_(True)).order_by(Workspace.name)
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_context_payload(
        db: AsyncSession,
        user: Any,
        requested_workspace_id: str | None = None,
    ) -> dict[str, Any]:
        """Build the department/capability payload consumed by the frontend shell."""
        roles = getattr(user, "roles", []) or []
        is_superuser = bool(getattr(user, "is_superuser", False))

        context = await WorkspaceService.resolve_context(
            db,
            str(getattr(user, "id")),
            roles,
            is_superuser,
            requested_workspace_id,
        )
        workspaces = await WorkspaceService.visible_workspaces(
            db, str(getattr(user, "id")), roles, is_superuser
        )
        is_system_admin = WorkspaceService.is_system_admin(roles, is_superuser)
        is_department_manager = is_system_admin or WorkspaceService.is_supervisor(roles)
        capabilities = {
            "can_view_all_workspaces": True,
            "can_manage_active_workspace": is_department_manager,
            "can_manage_payroll": WorkspaceService.is_payroll_admin(roles, is_superuser),
            "can_access_payroll": WorkspaceService.is_payroll_viewer(roles, is_superuser),
            "can_manage_pay_profiles": WorkspaceService.can_manage_pay_profiles(
                roles, is_superuser
            ),
            "can_review_payroll_tasks": WorkspaceService.is_payroll_viewer(
                roles, is_superuser
            ),
            "can_view_global_schedule": is_department_manager,
            "can_view_hr_directory": is_system_admin or WorkspaceService.is_hr(roles),
            "is_system_admin": is_system_admin,
        }

        def workspace_dict(workspace: Workspace) -> dict[str, Any]:
            return {
                "id": workspace.id,
                "name": workspace.name,
                "slug": workspace.slug,
                "color": workspace.color,
                "timezone": workspace.timezone,
                "is_active": workspace.is_active,
                "membership_role": None,
                "is_home": False,
                "can_manage": is_department_manager,
            }

        workspace_rows = [workspace_dict(workspace) for workspace in workspaces]

        return {
            "active_workspace_id": None,
            "home_workspace_id": None,
            "is_global": context.is_global,
            "can_manage": capabilities["can_manage_active_workspace"],
            "capabilities": capabilities,
            "manageable_workspaces": [
                workspace for workspace in workspace_rows if workspace["can_manage"]
            ],
            "workspaces": workspace_rows,
        }

    @staticmethod
    async def require_workspace_role(
        db: AsyncSession,
        user: object,
        workspace_id: str,
        required_role: str,
        requested_workspace_id: str | None = None,
    ) -> None:
        roles = getattr(user, "roles", []) or []
        is_superuser = bool(getattr(user, "is_superuser", False))
        if WorkspaceService.is_admin(roles, is_superuser):
            return
        if required_role == "supervisor" and WorkspaceService.is_supervisor(roles):
            return
        raise ForbiddenError("This action requires the supervisor role")

    @staticmethod
    async def assign_membership(
        db: AsyncSession,
        workspace_id: str,
        user_id: str,
        membership_role: str,
        is_home: bool,
        actor_id: str,
    ) -> WorkspaceMembership:
        """Legacy compatibility writer. Membership rows no longer grant access."""
        if membership_role != "supervisor":
            raise BadRequestError("Workspace assignments are only for supervisors")
        workspace = await db.get(Workspace, workspace_id)
        user = await db.get(User, user_id)
        if not workspace or not workspace.is_active:
            raise NotFoundError("Workspace", workspace_id)
        if not user:
            raise NotFoundError("User", user_id)

        existing = await db.scalar(
            select(WorkspaceMembership).where(
                WorkspaceMembership.workspace_id == workspace_id,
                WorkspaceMembership.user_id == user_id,
            )
        )
        current_home = await db.scalar(
            select(WorkspaceMembership).where(
                WorkspaceMembership.user_id == user_id,
                WorkspaceMembership.is_home.is_(True),
                WorkspaceMembership.is_active.is_(True),
                WorkspaceMembership.id != (existing.id if existing else ""),
            )
        )
        if is_home and current_home:
            raise BadRequestError("The user already has a home workspace")

        old_values = record_to_dict(existing) if existing else None
        if existing:
            existing.membership_role = membership_role
            existing.is_home = is_home or existing.is_home
            existing.is_active = True
            existing.last_modified_by = actor_id
            record = existing
        else:
            record = WorkspaceMembership(
                id=str(uuid4()),
                workspace_id=workspace_id,
                user_id=user_id,
                membership_role=membership_role,
                is_home=is_home,
                is_active=True,
                created_by=actor_id,
                last_modified_by=actor_id,
            )
            db.add(record)
        await AuditLogService.log_event(
            db,
            entity="workspace_membership",
            record_id=record.id,
            action="create" if old_values is None else "update",
            actor_id=actor_id,
            old_values=old_values,
            new_values=record_to_dict(record),
        )
        await db.commit()
        await db.refresh(record)
        return record
