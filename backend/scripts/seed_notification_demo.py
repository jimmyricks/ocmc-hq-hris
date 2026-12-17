"""Seed representative in-app notifications for local mobile/UI development.

Run from backend/:

    .venv/bin/python scripts/seed_notification_demo.py
    .venv/bin/python scripts/seed_notification_demo.py --usernames admin employee.oneheart.1

By default every active user receives the same visual matrix: task, project,
activity, payroll, and general notifications spread across today, yesterday,
the last 7 days, and the last 30 days. Rows are idempotent through dedupe_key.
"""

import argparse
import asyncio
import sys
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.framework.models.auth import User  # noqa: E402
from app.core.loader import load_modules  # noqa: E402
from app.modules.collaboration_audit.models import Notification  # noqa: E402
from app.modules.collaboration_audit.services import NotificationService  # noqa: E402
from app.modules.project_tasks.models import Project, Task  # noqa: E402


def _demo_rows(task_id: str, project_id: str, actor_name: str) -> list[dict]:
    long_task_message = (
        f"{actor_name} assigned you to “Launch assets QA”. Review the checklist, "
        "confirm the final copy, upload the corrected exports, coordinate with the "
        "project team, and flag any blockers before the end of shift tomorrow."
    )
    return [
        {
            "slug": "today-task-assigned",
            "age": timedelta(hours=1),
            "reference_entity": "task",
            "reference_id": task_id,
            "type": "task_assigned",
            "message": long_task_message,
            "use_actor": True,
        },
        {
            "slug": "today-payroll-review",
            "age": timedelta(hours=4),
            "reference_entity": "payroll_period",
            "reference_id": f"demo-payroll-{uuid4().hex[:8]}",
            "type": "payroll_review",
            "message": "Payroll period “December 16–31” is ready. Review the tasks pending inclusion.",
        },
        {
            "slug": "yesterday-submission-reviewed",
            "age": timedelta(days=1, hours=2),
            "reference_entity": "task",
            "reference_id": task_id,
            "type": "submission_reviewed",
            "message": f"{actor_name} approved your submission for “Launch assets QA”.",
            "use_actor": True,
        },
        {
            "slug": "yesterday-planner-activity",
            "age": timedelta(days=1, hours=7),
            "reference_entity": "planner_event",
            "reference_id": f"demo-planner-{uuid4().hex[:8]}",
            "type": "planner_event_updated",
            "message": "The design critique activity was moved to Friday at 2:00 PM.",
        },
        {
            "slug": "week-project-milestone",
            "age": timedelta(days=3),
            "reference_entity": "project",
            "reference_id": project_id,
            "type": "project_milestone_updated",
            "message": "The “Launch campaign” project milestone was rescheduled to next Monday.",
        },
        {
            "slug": "week-task-deadline",
            "age": timedelta(days=5),
            "reference_entity": "task",
            "reference_id": task_id,
            "type": "task_deadline_reminder",
            "message": "Reminder: “Launch assets QA” is due on December 22, 2026.",
        },
        {
            "slug": "week-revision-requested",
            "age": timedelta(days=6),
            "reference_entity": "task",
            "reference_id": task_id,
            "type": "revision_requested",
            "message": f"{actor_name} sent your submission for “Homepage hero artwork” back for revision. Remarks: Tighten the crop and re-export the mobile banner.",
            "use_actor": True,
        },
        {
            "slug": "month-payroll-approved",
            "age": timedelta(days=12),
            "reference_entity": "payroll_run",
            "reference_id": f"demo-payroll-run-{uuid4().hex[:8]}",
            "type": "payroll_approved",
            "message": "Your payroll for “November 16–30” has been approved.",
        },
        {
            "slug": "month-project-update",
            "age": timedelta(days=21),
            "reference_entity": "project",
            "reference_id": project_id,
            "type": "project_updated",
            "message": "The “Launch campaign” project brief was updated with the latest client feedback.",
        },
        {
            "slug": "month-general-security",
            "age": timedelta(days=28),
            "reference_entity": "short_link",
            "reference_id": f"demo-link-{uuid4().hex[:8]}",
            "type": "link_blocked",
            "message": "Your short link launch-signup was deactivated because its destination was flagged by a security scan.",
        },
    ]


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--usernames",
        nargs="+",
        help="Specific usernames to seed. Defaults to every active user in the local database.",
    )
    args = parser.parse_args()

    load_modules()
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as db:
        if args.usernames:
            users = list((await db.scalars(select(User).where(User.username.in_(args.usernames)))).all())
            missing = sorted(set(args.usernames) - {user.username for user in users})
            if missing:
                print(f"warning: usernames not found: {', '.join(missing)}")
        else:
            users = list((await db.scalars(select(User).where(User.is_active.is_(True)))).all())
        if not users:
            raise SystemExit("No users found to seed")

        task = await db.scalar(select(Task).order_by(Task.created_at.desc()).limit(1))
        project = await db.scalar(select(Project).order_by(Project.created_at.desc()).limit(1))
        task_id = task.id if task else f"demo-task-{uuid4().hex[:8]}"
        project_id = project.id if project else f"demo-project-{uuid4().hex[:8]}"

        first_user_ids = {user.id for user in users}
        actor = await db.scalar(
            select(User)
            .where(User.avatar_path.is_not(None), User.id.notin_(first_user_ids))
            .limit(1)
        )
        if actor is None:
            actor = await db.scalar(select(User).where(User.username.like("supervisor.%")).limit(1))
        if actor is None:
            actor = users[0]

        created = 0
        skipped = 0
        now = datetime.utcnow()
        rows = _demo_rows(task_id, project_id, actor.full_name)
        for user in users:
            for spec in rows:
                dedupe_key = f"demo-notification:{user.id}:{spec['slug']}"
                exists = await db.scalar(
                    select(Notification.id).where(Notification.dedupe_key == dedupe_key)
                )
                if exists:
                    skipped += 1
                    continue
                actor_id = actor.id if spec.get("use_actor") else "system"
                notification = await NotificationService.create_notification(
                    db,
                    user_id=user.id,
                    reference_entity=spec["reference_entity"],
                    reference_id=spec["reference_id"],
                    type=spec["type"],
                    message=spec["message"],
                    actor_id=actor_id,
                    dedupe_key=dedupe_key,
                )
                notification.created_at = now - spec["age"]
                created += 1

        await db.commit()
    await engine.dispose()
    print(f"notification demo seed complete: +{created} created, ={skipped} skipped, users={len(users)}")


if __name__ == "__main__":
    asyncio.run(main())
