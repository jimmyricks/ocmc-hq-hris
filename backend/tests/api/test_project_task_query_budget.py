"""Query-count and latency baseline for the project task list.

The query count for a request must not grow with the number of rows. The
timings are recorded for the Phase 1 comparison and printed with `-s`.
"""

from __future__ import annotations

import time

import pytest

from tests.api.test_project_task_api_20260723 import (  # noqa: F401
    _create_project,
    _create_tables,
    _create_task,
    _create_task_type,
    admin_id,
)


async def _create_assigned_tasks(superuser_client, admin_id, record_id_factory, count, project_id, task_type_id):
    task_ids = []
    for _ in range(count):
        task = await _create_task(
            superuser_client, project_id, task_type_id, record_id_factory
        )
        task_id = task["id"]
        await superuser_client.post(f"/api/project-tasks/tasks/{task_id}/assign", json={"user_id": admin_id})
        task_ids.append(task_id)
    return task_ids


async def _measure(query_counter, call):
    before = len(query_counter)
    started = time.perf_counter()
    response = await call()
    elapsed_ms = (time.perf_counter() - started) * 1000
    return response, len(query_counter) - before, elapsed_ms


@pytest.mark.asyncio
async def test_task_list_query_count_does_not_grow_with_rows(
    superuser_client, admin_id, record_id_factory, query_counter
):
    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(superuser_client, record_id_factory)
    await superuser_client.post(
        f"/api/project-tasks/projects/{project['id']}/members",
        json={"user_id": admin_id, "role": "manager"},
    )

    task_ids = await _create_assigned_tasks(
        superuser_client, admin_id, record_id_factory, 5, project["id"], task_type["id"]
    )
    small_page, small_page_queries, small_page_ms = await _measure(
        query_counter, lambda: superuser_client.get("/api/project-tasks/tasks")
    )
    small_my_tasks, small_my_tasks_queries, small_my_tasks_ms = await _measure(
        query_counter, lambda: superuser_client.get("/api/project-tasks/my-tasks", params={"status": "all"})
    )

    task_ids += await _create_assigned_tasks(
        superuser_client, admin_id, record_id_factory, 20, project["id"], task_type["id"]
    )
    large_page, large_page_queries, large_page_ms = await _measure(
        query_counter, lambda: superuser_client.get("/api/project-tasks/tasks")
    )
    large_my_tasks, large_my_tasks_queries, large_my_tasks_ms = await _measure(
        query_counter, lambda: superuser_client.get("/api/project-tasks/my-tasks", params={"status": "all"})
    )

    print(
        f"\nBASELINE page: 5 rows -> {small_page_queries} queries, {small_page_ms:.1f} ms; "
        f"25 rows -> {large_page_queries} queries, {large_page_ms:.1f} ms"
        f"\nBASELINE my-tasks: 5 rows -> {small_my_tasks_queries} queries, {small_my_tasks_ms:.1f} ms; "
        f"25 rows -> {large_my_tasks_queries} queries, {large_my_tasks_ms:.1f} ms"
    )
    assert small_page.status_code == large_page.status_code == 200
    assert small_my_tasks.status_code == large_my_tasks.status_code == 200
    assert large_page_queries == small_page_queries
    assert large_my_tasks_queries == small_my_tasks_queries
