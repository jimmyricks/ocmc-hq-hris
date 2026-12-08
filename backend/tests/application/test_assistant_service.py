from types import SimpleNamespace
from datetime import datetime, timedelta

import pytest
from sqlalchemy import update
from tests.conftest import TEST_DATABASE_URL, truncate_all
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.application.services import assistant_service as assistant_service_module
from app.application.services.assistant_service import (
    AssistantService,
    TOOL_BY_NAME,
    UpdateTaskArgs,
)
from app.application.services.assistant_pending_action_service import (
    AssistantPendingActionService,
)
from app.modules.assistant.models import AssistantPendingAction


class FakeCompletions:
    def __init__(self, *messages):
        self.messages = list(messages)
        self.calls = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=self.messages.pop(0))]
        )


def make_tool_call(name: str, arguments: str):
    return SimpleNamespace(
        id="call-1",
        function=SimpleNamespace(name=name, arguments=arguments),
    )


@pytest.fixture(autouse=True)
def reset_provider_throttle():
    throttle = assistant_service_module._PROVIDER_THROTTLE
    throttle._requests.clear()
    throttle._tokens.clear()


@pytest.mark.asyncio
async def test_read_tool_executes_and_the_model_returns_an_answer():
    completions = FakeCompletions(
        SimpleNamespace(
            content=None,
            tool_calls=[make_tool_call("list_projects", '{"query":"Tour"}')],
        ),
        SimpleNamespace(content="I found one project.", tool_calls=None),
    )
    executed = []

    async def execute(name, arguments):
        executed.append((name, arguments))
        return {"data": [{"name": "Tour"}]}

    result = await AssistantService(
        SimpleNamespace(chat=SimpleNamespace(completions=completions))
    ).respond(
        message="Find Tour",
        history=[],
        execute_tool=execute,
        user_id="user-1",
    )

    assert result.answer == "I found one project."
    assert executed == [("list_projects", {"query": "Tour"})]
    assert len(completions.calls) == 2


def test_tool_allowlist_excludes_other_workspace_entities():
    assert "delete_project" in TOOL_BY_NAME
    assert "delete_task" in TOOL_BY_NAME
    assert "delete_payroll_period" not in TOOL_BY_NAME


def test_task_update_requires_at_least_one_field():
    with pytest.raises(ValueError):
        UpdateTaskArgs.model_validate({"id": "task-1"})


@pytest.mark.asyncio
async def test_pending_action_expires():
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as connection:
        await truncate_all(connection)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as db:
        service = AssistantPendingActionService(db)
        token = await service.create(
            user_id="user-1",
            conversation_id="chat-1",
            tool_name="delete_task",
            arguments={"id": "task-1"},
        )
        await db.execute(
            update(AssistantPendingAction)
            .where(AssistantPendingAction.user_id == "user-1")
            .values(expires_at=datetime.utcnow() - timedelta(seconds=1))
        )
        await db.commit()

        assert await service.consume(
            token=token,
            user_id="user-1",
            conversation_id="chat-1",
        ) is None

    await engine.dispose()
