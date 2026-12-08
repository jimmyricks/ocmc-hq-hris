"""Query-count and latency baseline for the project task list.

The query count for a request must not grow with the number of rows. The
timings are recorded for the Phase 1 comparison and printed with `-s`.
"""

from __future__ import annotations

import time

import pytest

from tests.api.test_project_task_api_20260723 import _create_tables, admin_id  # noqa: F401


async def _create_assigned_tasks(superuser_client, admin_id, record_id_factory, count, project_id, task_type_id):
    task_ids = []
    for _ in range(count):
        task_id = (
            await superuser_client.post(
                "/api/project-tasks/tasks",
                json={
                    "project_id": project_id,
                    "task_type_id": task_type_id,
                    "title": f"Task-{record_id_factory('task')}",
                },
            )
        ).json()["data"]["id"]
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
    project = (
        await superuser_client.post(
            "/api/entity/project",
            json={"data": {"name": f"Project-{record_id_factory('proj')}", "manager_id": admin_id}},
        )
    ).json()["data"]
    task_type = (
        await superuser_client.post(
            "/api/entity/task_type",
            json={"data": {"name": f"TaskType-{record_id_factory('tt')}", "unit": "per_task"}},
        )
    ).json()["data"]

    await superuser_client.post("/api/entity/project_member", json={"data": {"project_id": project["id"], "user_id": admin_id}})
    task_ids = await _create_assigned_tasks(
        superuser_client, admin_id, record_id_factory, 5, project["id"], task_type["id"]
    )
    small_list, small_queries, small_ms = await _measure(
        query_counter, lambda: superuser_client.get("/api/entity/task/list")
    )
    small_page, small_page_queries, small_page_ms = await _measure(
        query_counter, lambda: superuser_client.get("/api/project-tasks/tasks")
    )
    small_summary, small_summary_queries, small_summary_ms = await _measure(
        query_counter,
        lambda: superuser_client.post("/api/project-tasks/tasks/summaries", json={"task_ids": task_ids}),
    )

    task_ids += await _create_assigned_tasks(
        superuser_client, admin_id, record_id_factory, 20, project["id"], task_type["id"]
    )
    large_list, large_queries, large_ms = await _measure(
        query_counter, lambda: superuser_client.get("/api/entity/task/list")
    )
    large_page, large_page_queries, large_page_ms = await _measure(
        query_counter, lambda: superuser_client.get("/api/project-tasks/tasks")
    )
    large_summary, large_summary_queries, large_summary_ms = await _measure(
        query_counter,
        lambda: superuser_client.post("/api/project-tasks/tasks/summaries", json={"task_ids": task_ids}),
    )

    print(
        f"\nBASELINE task list: 5 rows -> {small_queries} queries, {small_ms:.1f} ms; "
        f"25 rows -> {large_queries} queries, {large_ms:.1f} ms"
        f"\nBASELINE page: 5 rows -> {small_page_queries} queries, {small_page_ms:.1f} ms; "
        f"25 rows -> {large_page_queries} queries, {large_page_ms:.1f} ms"
        f"\nBASELINE summaries: 5 ids -> {small_summary_queries} queries, {small_summary_ms:.1f} ms; "
        f"25 ids -> {large_summary_queries} queries, {large_summary_ms:.1f} ms"
    )
    assert small_list.status_code == large_list.status_code == 200
    assert small_summary.status_code == large_summary.status_code == 200
    assert large_queries == small_queries
    assert large_summary_queries == small_summary_queries
    assert small_page.status_code == large_page.status_code == 200
    assert large_page_queries == small_page_queries
