import json
from types import SimpleNamespace

import pytest
from fastapi import BackgroundTasks
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.features import assistant as assistant_api
from app.api.features.assistant_tools import AssistantToolGateway
from app.application.services import assistant_service as assistant_service_module
from app.core.config import settings
from app.core.security import CurrentUser, require_authenticated_user
from app.modules.assistant.models import (
    AssistantConversation,
    AssistantDailyUsage,
    AssistantMessage,
    AssistantPendingAction,
)
from app.modules.workspaces.services import WorkspaceService


class FakeGroqClient:
    def __init__(self, *messages):
        self.messages = list(messages)
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self.create_completion)
        )

    async def create_completion(self, **kwargs):
        return SimpleNamespace(
            choices=[SimpleNamespace(message=self.messages.pop(0))]
        )

    async def close(self):
        return None


def make_tool_call(name: str, arguments: str):
    return SimpleNamespace(
        id="call-1",
        function=SimpleNamespace(name=name, arguments=arguments),
    )


ASSISTANT_TABLES = (
    AssistantConversation.__table__,
    AssistantMessage.__table__,
    AssistantDailyUsage.__table__,
    AssistantPendingAction.__table__,
)


async def create_assistant_tables(engine):
    async with engine.begin() as connection:
        for table in ASSISTANT_TABLES:
            await connection.run_sync(table.create, checkfirst=True)


def mock_workspace_context(monkeypatch):
    async def resolve_context(*args, **kwargs):
        return SimpleNamespace(active_workspace_id=None)

    monkeypatch.setattr(WorkspaceService, "resolve_context", resolve_context)


@pytest.fixture(autouse=True)
def reset_provider_throttle():
    throttle = assistant_service_module._PROVIDER_THROTTLE
    throttle._requests.clear()
    throttle._tokens.clear()


@pytest.mark.asyncio
async def test_assistant_auth_dependency_rejects_anonymous_users():
    with pytest.raises(HTTPException) as error:
        await require_authenticated_user(
            CurrentUser(id="anonymous", username="anonymous", roles=[])
        )
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_write_executes_immediately_without_confirmation(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    await create_assistant_tables(engine)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    client = FakeGroqClient(
        SimpleNamespace(
            content=None,
            tool_calls=[make_tool_call("create_project", '{"name":"Launch"}')],
        ),
        SimpleNamespace(content="Created Launch.", tool_calls=None),
    )
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-key")
    mock_workspace_context(monkeypatch)
    monkeypatch.setattr(assistant_api, "create_groq_client", lambda: client)
    executed = []

    async def execute(self, name, arguments):
        executed.append((name, arguments))
        return {"id": "p1", "name": "Launch"}

    monkeypatch.setattr(AssistantToolGateway, "execute", execute)
    user = CurrentUser(id="owner", username="owner", roles=["User"])

    async with session_factory() as db:
        response = await assistant_api.assistant_chat(
            assistant_api.AssistantChatRequest(
                message="Create a project called Launch",
                conversation_id="chat-direct",
            ),
            BackgroundTasks(),
            user,
            db,
            "Bearer test",
            None,
            None,
            None,
            None,
            None,
        )
        assert response["data"]["answer"] == "Created Launch."
        assert "confirmation_token" not in response["data"]
        assert executed == [
            (
                "create_project",
                {
                    "name": "Launch",
                    "manager_id": "owner",
                    "project_type": "general",
                    "status": "active",
                },
            )
        ]

    await engine.dispose()


@pytest.mark.asyncio
async def test_pending_write_is_user_bound_and_consumed_once(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    await create_assistant_tables(engine)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    client = FakeGroqClient(
        SimpleNamespace(
            content=None,
            tool_calls=[make_tool_call("delete_task", '{"id":"t1"}')],
        )
    )
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-key")
    mock_workspace_context(monkeypatch)
    monkeypatch.setattr(assistant_api, "create_groq_client", lambda: client)
    executed = []

    async def execute(self, name, arguments):
        executed.append((name, arguments))
        return {"id": "p1", "name": "Launch"}

    monkeypatch.setattr(AssistantToolGateway, "execute", execute)
    owner = CurrentUser(id="owner", username="owner", roles=["User"])

    async def chat(payload, user, db):
        return await assistant_api.assistant_chat(
            payload,
            BackgroundTasks(),
            user,
            db,
            "Bearer test",
            None,
            None,
            None,
            None,
            None,
        )

    async with session_factory() as db:
        proposal = await chat(
            assistant_api.AssistantChatRequest(
                message="Delete task t1",
                conversation_id="chat-1",
            ),
            owner,
            db,
        )
        token = proposal["data"]["confirmation_token"]
        assert executed == []
        assert proposal["data"]["pending_action"]["label"].startswith(
            "Delete task"
        )

        wrong_user = await chat(
            assistant_api.AssistantChatRequest(
                message="yes",
                conversation_id="chat-1",
                confirmation_token=token,
            ),
            CurrentUser(id="other", username="other", roles=["User"]),
            db,
        )
        assert isinstance(wrong_user, JSONResponse)
        assert json.loads(wrong_user.body)["code"] == "assistant_conversation_not_found"

        wrong_conversation = await chat(
            assistant_api.AssistantChatRequest(
                message="yes",
                conversation_id="chat-elsewhere",
                confirmation_token=token,
            ),
            owner,
            db,
        )
        assert isinstance(wrong_conversation, JSONResponse)
        assert executed == []

        confirmed = await chat(
            assistant_api.AssistantChatRequest(
                message="yes",
                conversation_id="chat-1",
                confirmation_token=token,
            ),
            owner,
            db,
        )
        assert confirmed["data"]["answer"].startswith("Done.")
        assert len(executed) == 1

        replay = await chat(
            assistant_api.AssistantChatRequest(
                message="yes",
                conversation_id="chat-1",
                confirmation_token=token,
            ),
            owner,
            db,
        )
        assert isinstance(replay, JSONResponse)
        assert replay.status_code == 409
        assert len(executed) == 1

    await engine.dispose()


@pytest.mark.asyncio
async def test_cancel_discards_a_proposed_write(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    await create_assistant_tables(engine)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    client = FakeGroqClient(
        SimpleNamespace(
            content=None,
            tool_calls=[make_tool_call("delete_task", '{"id":"t1"}')],
        )
    )
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-key")
    mock_workspace_context(monkeypatch)
    monkeypatch.setattr(assistant_api, "create_groq_client", lambda: client)
    executed = []

    async def execute(self, name, arguments):
        executed.append(name)
        return {}

    monkeypatch.setattr(AssistantToolGateway, "execute", execute)
    user = CurrentUser(id="user-1", username="employee", roles=["User"])

    async with session_factory() as db:
        proposal = await assistant_api.assistant_chat(
            assistant_api.AssistantChatRequest(
                message="Delete task t1",
                conversation_id="chat-2",
            ),
            BackgroundTasks(),
            user,
            db,
            "Bearer test",
            None,
            None,
            None,
            None,
            None,
        )
        cancelled = await assistant_api.assistant_chat(
            assistant_api.AssistantChatRequest(
                message="cancel",
                conversation_id="chat-2",
                confirmation_token=proposal["data"]["confirmation_token"],
            ),
            BackgroundTasks(),
            user,
            db,
            "Bearer test",
            None,
            None,
            None,
            None,
            None,
        )
        assert "cancelled" in cancelled["data"]["answer"]
        assert executed == []

    await engine.dispose()
