"""Composable SQL select queries for project-task read models.

These helpers select explicit fields for one business concept. They are not a
generic entity API: routers still own permissions, filtering, pagination, and
response schemas.
"""
from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql import Select

from app.core.framework.models.auth import User
from app.modules.project_tasks.models import Task, TaskAssignment


def parent_task_ids_with_subtasks_select() -> Select:
    """Select every task id referenced as a parent by at least one subtask."""
    child_task = aliased(Task)
    return select(child_task.parent_task_id).where(
        child_task.parent_task_id.is_not(None)
    )


def assignee_display_name_expression():
    """The canonical human-readable assignee name used by task read models.

    Prefers the shortest personal name — nickname, then first, then last — so
    dense list rows stay compact, and degrades to the fuller identity fields
    only when no short name exists.
    """
    return func.coalesce(
        func.nullif(User.nickname, ""),
        func.nullif(User.first_name, ""),
        func.nullif(User.last_name, ""),
        func.nullif(User.full_name, ""),
        func.nullif(User.username, ""),
        User.email,
    )


def _active_assignee_ordering():
    return (
        TaskAssignment.idx.desc(),
        TaskAssignment.created_at.desc(),
        TaskAssignment.id,
    )


def active_assignee_display_select(task_ids: Iterable[str] | None = None) -> Select:
    """Select each task's active assignee id and canonical display name.

    A task can have historical rows in ``task_assignment``. This query returns
    at most one active row per task, choosing the highest ``idx`` assignment and
    using deterministic timestamps/ids only as tie-breakers.
    """
    ranked = (
        select(
            TaskAssignment.task_id.label("task_id"),
            TaskAssignment.user_id.label("assignee_user_id"),
            assignee_display_name_expression().label("assignee_name"),
            User.avatar_path.label("assignee_avatar_path"),
            func.row_number()
            .over(
                partition_by=TaskAssignment.task_id,
                order_by=_active_assignee_ordering(),
            )
            .label("assignee_rank"),
        )
        .join(User, User.id == TaskAssignment.user_id)
        .where(TaskAssignment.is_active.is_(True))
    )
    if task_ids is not None:
        ranked = ranked.where(TaskAssignment.task_id.in_(list(task_ids)))

    ranked_subquery = ranked.subquery("active_assignee_display_ranked")
    return select(
        ranked_subquery.c.task_id,
        ranked_subquery.c.assignee_user_id,
        ranked_subquery.c.assignee_name,
        ranked_subquery.c.assignee_avatar_path,
    ).where(ranked_subquery.c.assignee_rank == 1)


def active_assignee_display_lateral(task_id_column):
    """Return a lateral select of the canonical active assignee for one task.

    Use this inside a larger task-scoped query when the task ids are not known
    in advance. PostgreSQL only executes the lateral lookup for rows emitted by
    the outer query, instead of ranking every active assignment in the table.
    """
    return (
        select(
            TaskAssignment.task_id.label("task_id"),
            TaskAssignment.user_id.label("assignee_user_id"),
            assignee_display_name_expression().label("assignee_name"),
        )
        .join(User, User.id == TaskAssignment.user_id)
        .where(
            TaskAssignment.task_id == task_id_column,
            TaskAssignment.is_active.is_(True),
        )
        .order_by(*_active_assignee_ordering())
        .limit(1)
        .lateral("active_assignee_display")
    )
