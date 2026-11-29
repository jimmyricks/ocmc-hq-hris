from types import SimpleNamespace

import pytest

from app.core.exceptions import BadRequestError
from app.modules.project_tasks.entities import TaskAPI, WorkflowOwnedEntityAPI
from app.modules.project_tasks.models.task import Task


@pytest.mark.asyncio
async def test_generic_task_updates_cannot_change_workflow_status():
    task = Task(id="task-1", status="pending")
    api = TaskAPI()

    with pytest.raises(BadRequestError, match="authorized workflow transition"):
        await api.before_update(task, {"status": "done"}, SimpleNamespace(extra={}))


@pytest.mark.asyncio
async def test_generic_submission_writes_are_rejected():
    api = WorkflowOwnedEntityAPI()

    create_error = await api.validate_create({"status": "approved"}, None)
    update_error = await api.validate_update("submission-1", {"status": "approved"}, None)
    delete_error = await api.validate_delete(SimpleNamespace(id="submission-1"), None)

    assert create_error and create_error["_error"]
    assert update_error and update_error["_error"]
    assert delete_error and delete_error["_error"]
