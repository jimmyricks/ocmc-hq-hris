from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.infrastructure.database.repositories.workflow_repository import (
    WorkflowRepository,
)


@pytest.mark.asyncio
async def test_validate_transition_reuses_loaded_workflow_and_record():
    db = AsyncMock()
    repository = WorkflowRepository(db)
    workflow = SimpleNamespace(state_links=[])
    record = SimpleNamespace(created_by="owner")
    user = SimpleNamespace(id="owner", roles=[])

    result = await repository.validate_transition(
        "task",
        "in_progress",
        "submit",
        user,
        "TASK-1",
        workflow=workflow,
        doc=record,
    )

    assert result == (
        False,
        None,
        "Action 'submit' not available from state 'in_progress'",
    )
    db.execute.assert_not_awaited()
