"""Add synthetic employees and employee-specific rates to the local payroll demo."""

import argparse
import asyncio
import secrets
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import async_session_maker
from app.core.framework.models.auth import Role, User
from app.core.security import get_password_hash
from app.modules.payroll.models import PayrollPeriod, UserTaskRate
from app.modules.project_tasks.models import TaskType
from app.modules.workspaces.models import Workspace, WorkspaceMembership

PERIOD_ID = "d5212f46-fc48-4528-aecd-e7fedf37d4ab"
WORKSPACE_ID = "workspace-one-heart"
EMPLOYEE_COUNT = 8
TASK_RATES = {
    "Caption": (Decimal("25.00"), Decimal("2.00")),
    "Pitch Deck": (Decimal("500.00"), Decimal("20.00")),
    "Poster": (Decimal("150.00"), Decimal("5.00")),
    "Reel": (Decimal("250.00"), Decimal("10.00")),
    "other": (Decimal("75.00"), Decimal("3.00")),
}


def stable_id(value: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"oc-hq-payroll-demo:{value}"))


def require_local_payroll_database() -> None:
    database_url = make_url(settings.DATABASE_URL)
    if (
        database_url.get_backend_name() != "postgresql"
        or database_url.host not in {"localhost", "127.0.0.1", "::1"}
        or database_url.database != "oc_hq"
    ):
        raise RuntimeError(
            "Demo seeding is restricted to the local PostgreSQL database named oc_hq."
        )


async def seed_demo_employees() -> tuple[int, int]:
    require_local_payroll_database()

    async with async_session_maker() as db:
        period = await db.get(PayrollPeriod, PERIOD_ID)
        workspace = await db.get(Workspace, WORKSPACE_ID)
        role = await db.scalar(select(Role).where(Role.name == "Employee"))
        creator = await db.scalar(select(User).where(User.username == "admin"))
        if not period or period.status != "open":
            raise RuntimeError("The target payroll period must exist and remain open.")
        if not workspace or not role or not creator:
            raise RuntimeError("Expected workspace, Employee role, or admin user is missing.")

        task_types = (
            await db.scalars(
                select(TaskType).where(
                    TaskType.workspace_id == WORKSPACE_ID,
                    TaskType.name.in_(TASK_RATES),
                )
            )
        ).all()
        task_types_by_name = {task_type.name: task_type for task_type in task_types}
        if set(task_types_by_name) != set(TASK_RATES):
            raise RuntimeError("The expected One Heart task types are not available.")
        if any(task_type.unit == "per_hour" for task_type in task_types):
            raise RuntimeError("Demo overrides must only use deliverable-based task types.")

        password_hash = get_password_hash(secrets.token_urlsafe(32))
        added_users = 0
        added_rates = 0

        for index in range(1, EMPLOYEE_COUNT + 1):
            username = f"payroll.demo.{index:02d}"
            user_id = stable_id(f"user:{index:02d}")
            full_name = f"Payroll Demo Employee {index:02d}"
            user = await db.scalar(
                select(User)
                .options(selectinload(User.roles))
                .where(User.username == username)
            )
            if user is None:
                user = User(
                    id=user_id,
                    username=username,
                    email=f"{username}@example.invalid",
                    full_name=full_name,
                    first_name="Payroll Demo",
                    last_name=f"Employee {index:02d}",
                    employee_id=f"DEMO-{index:03d}",
                    department="Payroll Demo",
                    site=workspace.name,
                    hashed_password=password_hash,
                    is_active=True,
                    is_superuser=False,
                )
                user.roles.append(role)
                db.add(user)
                await db.flush()
                added_users += 1
            elif user.id != user_id or user.email != f"{username}@example.invalid":
                raise RuntimeError(f"Existing account conflicts with demo user {username}.")
            elif role not in user.roles:
                user.roles.append(role)

            membership = await db.scalar(
                select(WorkspaceMembership).where(
                    WorkspaceMembership.workspace_id == WORKSPACE_ID,
                    WorkspaceMembership.user_id == user.id,
                )
            )
            if membership is None:
                db.add(
                    WorkspaceMembership(
                        id=stable_id(f"membership:{index:02d}"),
                        workspace_id=WORKSPACE_ID,
                        user_id=user.id,
                        membership_role="employee",
                        is_home=True,
                        is_active=True,
                        created_by=creator.id,
                        last_modified_by=creator.id,
                    )
                )
            elif not membership.is_active or membership.membership_role != "employee":
                raise RuntimeError(f"Existing workspace membership for {username} differs.")

            for task_type_name, (base_rate, increment) in TASK_RATES.items():
                task_type = task_types_by_name[task_type_name]
                rate_value = base_rate + increment * (index - 1)
                existing_rate = await db.scalar(
                    select(UserTaskRate).where(
                        UserTaskRate.workspace_id == WORKSPACE_ID,
                        UserTaskRate.task_type_id == task_type.id,
                        UserTaskRate.user_id == user.id,
                    )
                )
                if existing_rate is not None:
                    if Decimal(str(existing_rate.rate)) != rate_value:
                        raise RuntimeError(
                            f"Existing demo rate for {username} / {task_type_name} differs."
                        )
                    continue

                db.add(
                    UserTaskRate(
                        id=stable_id(f"rate:{index:02d}:{task_type.id}"),
                        workspace_id=WORKSPACE_ID,
                        task_type_id=task_type.id,
                        user_id=user.id,
                        rate=rate_value,
                        created_by=creator.id,
                        last_modified_by=creator.id,
                    )
                )
                added_rates += 1

        await db.commit()
        return added_users, added_rates


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="write the synthetic employee and rate records to local oc_hq",
    )
    args = parser.parse_args()
    if not args.apply:
        raise SystemExit("No database changes made. Re-run with --apply to seed local demo data.")

    users, rates = await seed_demo_employees()
    print(f"Added {users} synthetic employees and {rates} employee rate overrides.")
    print("No tasks, payroll entries, invoices, or ledger transactions were created.")


if __name__ == "__main__":
    asyncio.run(main())
