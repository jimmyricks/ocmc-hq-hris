"""Seed the built-in task type catalog from canonical workspace constants."""

from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import TASK_TYPES
from app.core.seeds import SeedResult
from app.modules.project_tasks.models import TaskType


async def seed_task_types(db: AsyncSession) -> SeedResult:
    result = SeedResult(entity="Task Types")
    for name in TASK_TYPES:
        type_id = str(uuid5(NAMESPACE_URL, f"ocmc-hq/task-type/{name.lower()}"))
        existing = await db.execute(
            select(TaskType.id).where(func.lower(TaskType.name) == name.lower()).limit(1)
        )
        # A renamed built-in still owns its deterministic id — skip it too.
        if existing.scalar_one_or_none() or await db.get(TaskType, type_id):
            result.skipped += 1
            continue

        db.add(
            TaskType(
                id=type_id,
                name=name,
                description="Built-in task type.",
                unit="per_deliverable",
                requires_approval=True,
            )
        )
        result.created += 1

    if result.created:
        await db.commit()
    return result
