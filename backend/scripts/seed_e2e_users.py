"""Create deterministic accounts only in the disposable E2E database."""

import asyncio
import os
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import async_session_maker
from app.core.framework.models.auth import Role, User
from app.core.loader import load_modules
from app.core.security import get_password_hash
from app.core.seeds import run_all_seeds
from app.modules.project_tasks.models import (
    Project,
    ProjectMember,
    Task,
    TaskAssignment,
    TaskType,
)
from app.modules.payroll.models import UserTaskRate
from app.modules.workspaces.models import Workspace, WorkspaceMembership

TEST_USERS = (
    ("e2e.admin", "E2E Administrator", "Administrator"),
    ("e2e.hr", "E2E Human Resources", "HR"),
    ("e2e.manager", "E2E Manager", "ProjectManager"),
    ("e2e.employee", "E2E Employee", "Employee"),
)


async def seed_users() -> None:
    load_modules()
    password = os.environ.get("E2E_TEST_PASSWORD", "test-only-change-me")
    async with async_session_maker() as db:
        await run_all_seeds(db)
        roles = {
            role.name: role
            for role in (
                await db.scalars(
                    select(Role).where(Role.name.in_({role for _, _, role in TEST_USERS}))
                )
            ).all()
        }
        for username, full_name, role_name in TEST_USERS:
            role = roles.get(role_name)
            if role is None:
                role = Role(name=role_name, description=f"Disposable E2E {role_name} role")
                db.add(role)
                await db.flush()
                roles[role_name] = role
            user = await db.scalar(
                select(User)
                .options(selectinload(User.roles))
                .where(User.username == username)
            )
            if user is None:
                first_name, _, last_name = full_name.partition(" ")
                user = User(
                    username=username,
                    email=f"{username}@example.invalid",
                    full_name=full_name,
                    first_name=first_name,
                    last_name=last_name,
                    hashed_password=get_password_hash(password),
                    is_active=True,
                    is_superuser=False,
                )
                user.roles.append(role)
                db.add(user)
            elif role not in user.roles:
                user.roles.append(role)
        await db.flush()

        employee = await db.scalar(select(User).where(User.username == "e2e.employee"))
        manager = await db.scalar(select(User).where(User.username == "e2e.manager"))
        workspace = await db.scalar(
            select(Workspace).where(Workspace.slug == "one-heart-creative-studios")
        )
        if employee is None or manager is None or workspace is None:
            raise RuntimeError("E2E users or the One Heart workspace were not seeded")

        task_type = await db.get(TaskType, "e2e-task-type")
        if task_type is None:
            task_type = TaskType(
                id="e2e-task-type",
                name="E2E text task",
                unit="task",
                requires_approval=True,
                submission_mode="text",
            )
            db.add(task_type)
        await db.flush()
        if await db.get(UserTaskRate, "e2e-task-rate") is None:
            db.add(
                UserTaskRate(
                    id="e2e-task-rate",
                    task_type_id=task_type.id,
                    user_id=employee.id,
                    rate=1,
                )
            )

        project = await db.get(Project, "e2e-project")
        if project is None:
            project = Project(
                id="e2e-project",
                workspace_id=workspace.id,
                name="E2E project",
                project_type="general",
                manager_id=manager.id,
                status="active",
                created_by=manager.id,
                last_modified_by=manager.id,
            )
            db.add(project)

        task = await db.get(Task, "e2e-task")
        if task is None:
            task = Task(
                id="e2e-task",
                project_id=project.id,
                workspace_id=workspace.id,
                task_type_id=task_type.id,
                title="E2E assigned task",
                status="in_progress",
                created_by=manager.id,
                last_modified_by=manager.id,
            )
            db.add(task)

        for user, role in ((employee, "member"), (manager, "manager")):
            member_id = f"e2e-project-member-{role}"
            if await db.get(ProjectMember, member_id) is None:
                db.add(
                    ProjectMember(
                        id=member_id,
                        project_id=project.id,
                        user_id=user.id,
                        role=role,
                        is_active=True,
                        created_by=manager.id,
                        last_modified_by=manager.id,
                    )
                )

        if await db.get(TaskAssignment, "e2e-assignment") is None:
            db.add(
                TaskAssignment(
                    id="e2e-assignment",
                    task_id=task.id,
                    user_id=employee.id,
                    assigned_by=manager.id,
                    assigned_at=datetime.utcnow(),
                    is_active=True,
                    status="active",
                    created_by=manager.id,
                    last_modified_by=manager.id,
                )
            )

        for user, role, is_home in (
            (employee, "employee", True),
            (manager, "supervisor", True),
        ):
            membership_id = f"e2e-workspace-member-{role}"
            if await db.get(WorkspaceMembership, membership_id) is None:
                db.add(
                    WorkspaceMembership(
                        id=membership_id,
                        workspace_id=workspace.id,
                        user_id=user.id,
                        membership_role=role,
                        is_home=is_home,
                        is_active=True,
                        created_by=manager.id,
                        last_modified_by=manager.id,
                    )
                )
        await db.commit()


if __name__ == "__main__":
    asyncio.run(seed_users())
