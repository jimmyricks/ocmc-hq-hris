from types import SimpleNamespace

import pytest

from app.modules.project_tasks.entities import TaskAPI
from app.modules.project_tasks.models import Project, TaskType


class FakeDB:
    def __init__(self, rows):
        self.rows = rows

    async def get(self, model, record_id):
        return self.rows.get((model, record_id))


def ctx_with(rows):
    return SimpleNamespace(db=FakeDB(rows))


@pytest.mark.asyncio
async def test_global_task_type_is_accepted_for_any_project_workspace():
    rows = {
        (Project, "p1"): SimpleNamespace(workspace_id="workspace-a"),
        (TaskType, "t1"): SimpleNamespace(workspace_id=None),
    }
    data = {"project_id": "p1", "task_type_id": "t1"}
    assert await TaskAPI().before_create(data, ctx_with(rows)) == data
