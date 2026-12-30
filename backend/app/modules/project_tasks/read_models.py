"""Composable task read-model builders shared by task and dashboard endpoints."""
from __future__ import annotations

from typing import Any, TypeVar

from pydantic import BaseModel
from sqlalchemy import JSON, func, select
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.avatar_service import avatar_url_for
from app.core.framework.models.infrastructure import Comment as CoreComment
from app.modules.project_tasks.models import (
    Project,
    Task,
    TaskAssignment,
    TaskCategory,
    TaskLink,
    TaskSubmission,
    TaskType,
)
from app.modules.project_tasks.queries import active_assignee_display_select
from app.modules.project_tasks.schemas import TaskDeliverable, TaskListItem, TaskRead


def task_list_item(task: Task, summary: dict[str, Any], links: list[dict[str, Any]] | None) -> TaskListItem:
    """One table row: the task plus its links, active assignee, and current deliverable."""
    return task_model(
        TaskListItem,
        task,
        links=links or [],
        project_name=summary["project_name"],
        task_type_name=summary["task_type_name"],
        category_name=summary["category_name"],
        subtask_count=summary.get("subtask_count", 0),
        comment_count=summary.get("comment_count", 0),
        assignee_user_id=summary["assignee_user_id"],
        assignee_name=summary["assignee_name"],
        assignee_avatar_url=summary["assignee_avatar_url"],
        deliverable=TaskDeliverable(
            submission_mode=summary["submission_mode"],
            deliverable_url=summary["deliverable_url"],
            deliverable_content=summary["deliverable_content"],
            deliverable_version=summary["deliverable_version"],
            has_deliverable=summary["has_deliverable"],
        ),
    )



ModelT = TypeVar("ModelT", bound=BaseModel)


def task_model(model: type[ModelT], task: Task, **joined: Any) -> ModelT:
    """Build a response model from the task's columns and derived properties, plus joined data."""
    fields = {name: getattr(task, name) for name in model.model_fields if hasattr(task, name)}
    return model.model_validate(fields | joined)


def task_links_json():
    """All links of a task as one JSON array, newest first, joined into the query that returns the task."""
    link = func.json_build_object(
        "id", TaskLink.id, "task_id", TaskLink.task_id, "url", TaskLink.url, "label", TaskLink.label
    )
    return (
        select(func.json_agg(aggregate_order_by(link, TaskLink.updated_at.desc()), type_=JSON))
        .where(TaskLink.task_id == Task.id)
        .correlate(Task)
        .scalar_subquery()
        .label("links")
    )


def latest_link_url(links: list[dict[str, Any]] | None) -> str | None:
    """The most recently updated link: the deliverable fallback when no submission has a link."""
    return links[0]["url"] if links else None


async def task_with_links(db: AsyncSession, task_id: str) -> tuple[Task, list[dict[str, Any]]]:
    task, links = (await db.execute(select(Task, task_links_json()).where(Task.id == task_id))).one()
    return task, links or []


async def task_page_rows(db: AsyncSession, query, page: int, page_size: int) -> list[tuple[Task, list[dict[str, Any]] | None]]:
    """One page of tasks with each task's links, in a single query."""
    result = await db.execute(
        query.add_columns(task_links_json())
        .order_by(Task.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [(task, links) for task, links in result.all()]


async def task_display_names(db: AsyncSession, task_ids: list[str]) -> dict[str, dict[str, Any]]:
    """Batch-resolve display names for a task's directly linked records."""
    if not task_ids:
        return {}
    rows = await db.execute(
        select(
            Task.id,
            Project.name.label("project_name"),
            TaskType.name.label("task_type_name"),
            TaskType.submission_mode.label("submission_mode"),
            TaskCategory.name.label("category_name"),
        )
        .outerjoin(Project, Project.id == Task.project_id)
        .outerjoin(TaskType, TaskType.id == Task.task_type_id)
        .outerjoin(TaskCategory, TaskCategory.id == Task.category_id)
        .where(Task.id.in_(task_ids))
    )
    return {
        task_id: {
            "project_name": project_name,
            "task_type_name": task_type_name,
            "category_name": category_name,
            "submission_mode": submission_mode or "link",
        }
        for task_id, project_name, task_type_name, submission_mode, category_name in rows.all()
    }


async def task_read_model(db: AsyncSession, task: Task, links: list[dict[str, Any]] | None) -> TaskRead:
    """Build one task response with the display names of its direct links."""
    display_names = (await task_display_names(db, [task.id])).get(task.id, {})
    subtask_count = int(await db.scalar(
        select(func.count(Task.id)).where(Task.parent_task_id == task.id)
    ) or 0)
    return task_model(
        TaskRead,
        task,
        links=links or [],
        project_name=display_names.get("project_name"),
        task_type_name=display_names.get("task_type_name"),
        category_name=display_names.get("category_name"),
        subtask_count=subtask_count,
    )


async def build_task_summaries(
    db: AsyncSession, task_ids: list[str], fallback_urls: dict[str, str | None]
) -> dict[str, dict[str, Any]]:
    """Return member-safe per-task summaries keyed by task id.

    Exposes only the active assignee and the current deliverable — never raw
    submission, approval, or payroll fields.
    """
    summaries: dict[str, dict[str, Any]] = {
        task_id: {
            "task_id": task_id,
            "project_name": None,
            "task_type_name": None,
            "category_name": None,
            "assignee_user_id": None,
            "assignee_name": None,
            "assignee_avatar_url": None,
            "submission_mode": "link",
            "deliverable_url": None,
            "deliverable_content": None,
            "deliverable_version": None,
            "has_deliverable": False,
            "subtask_count": 0,
            "comment_count": 0,
        }
        for task_id in task_ids
    }
    if not task_ids:
        return summaries

    for parent_id, count in (
        await db.execute(
            select(Task.parent_task_id, func.count(Task.id))
            .where(Task.parent_task_id.in_(task_ids))
            .group_by(Task.parent_task_id)
        )
    ).all():
        summary = summaries.get(parent_id)
        if summary:
            summary["subtask_count"] = int(count)

    for task_id, count in (
        await db.execute(
            select(CoreComment.record_id, func.count(CoreComment.id))
            .where(CoreComment.entity_name == "task", CoreComment.record_id.in_(task_ids))
            .group_by(CoreComment.record_id)
        )
    ).all():
        summary = summaries.get(task_id)
        if summary:
            summary["comment_count"] = int(count)

    for task_id, display_names in (await task_display_names(db, task_ids)).items():
        if task_id in summaries:
            summaries[task_id].update(display_names)

    for task_id, user_id, display_name, avatar_path in (
        await db.execute(active_assignee_display_select(task_ids))
    ).all():
        summary = summaries.get(task_id)
        if summary:
            summary["assignee_user_id"] = user_id
            summary["assignee_name"] = display_name
            summary["assignee_avatar_url"] = avatar_url_for(avatar_path)

    # Latest submission with a deliverable wins per task.
    for task_id, link, content, version in (
        await db.execute(
            select(
                TaskAssignment.task_id,
                TaskSubmission.external_link,
                TaskSubmission.content,
                TaskSubmission.version,
            )
            .join(
                TaskAssignment,
                TaskSubmission.task_assignment_id == TaskAssignment.id,
            )
            .where(TaskAssignment.task_id.in_(task_ids))
            .order_by(
                TaskSubmission.version.desc(), TaskSubmission.submitted_at.desc()
            )
        )
    ).all():
        summary = summaries.get(task_id)
        if (
            summary
            and summary["deliverable_version"] is None
            and (link or content)
        ):
            summary["deliverable_url"] = link
            summary["deliverable_content"] = content
            summary["deliverable_version"] = version
            summary["has_deliverable"] = True

    # Fall back to the task's current link when no submission link exists.
    for task_id, url in fallback_urls.items():
        summary = summaries.get(task_id)
        if summary and not summary["deliverable_url"] and url:
            summary["deliverable_url"] = url
            summary["has_deliverable"] = True

    # Fall back to the task's stored content when no submission has content.
    for task_id, stored_content in (
        await db.execute(
            select(Task.id, Task.deliverable_content).where(Task.id.in_(task_ids))
        )
    ).all():
        summary = summaries.get(task_id)
        if summary and not summary["deliverable_content"] and stored_content:
            summary["deliverable_content"] = stored_content
            summary["has_deliverable"] = True

    return summaries

