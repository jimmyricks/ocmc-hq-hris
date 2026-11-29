"""Authenticated chat contract for the self-hosted workspace assistant."""
from __future__ import annotations

import logging
import re
import uuid
from datetime import date
from importlib.util import find_spec
from typing import Any, Literal, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import (
    get_db,
    get_naming_service,
    get_rbac_service,
    get_row_scope_service,
    get_workflow_service,
)
from app.api.features.assistant_tools import AssistantToolGateway
from app.application.services.assistant_conversation_service import (
    AssistantConversationService,
    ConversationExpiredError,
    ConversationNotFoundError,
    ConversationWorkspaceMismatchError,
)
from app.application.services.assistant_pending_action_service import (
    AssistantPendingActionService,
)
from app.application.services.assistant_rate_limit_service import (
    AssistantRateLimitService,
    assistant_usage_date,
)
from app.application.services.assistant_service import (
    AssistantProviderRateLimitError,
    AssistantService,
    TOOL_BY_NAME,
    ToolExecutionError,
    create_groq_client,
)
from app.application.services.access_control.rbac_service import RBACAppService
from app.application.services.access_control.row_scope_service import RowScopeService
from app.application.services.documents.naming_service import NamingAppService
from app.application.services.workflows.workflow_service import WorkflowAppService
from app.core.config import settings
from app.core.security import CurrentUser, require_authenticated_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/assistant", tags=["assistant"])


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[str] = Field(default=None, max_length=128)
    confirmation_token: Optional[str] = Field(default=None, max_length=128)


class AssistantPendingActionResponse(BaseModel):
    label: str


class AssistantChatResponseData(BaseModel):
    answer: str
    conversation_id: str
    confirmation_token: Optional[str] = None
    pending_action: Optional[AssistantPendingActionResponse] = None
    usage: Optional[dict[str, Any]] = None
    provider_rate_limit: Optional[dict[str, Any]] = None


class AssistantChatResponse(BaseModel):
    status: Literal["success"] = "success"
    data: AssistantChatResponseData


class AssistantUsageResponse(BaseModel):
    status: Literal["success"] = "success"
    data: dict[str, Any]


class AssistantConversationListResponse(BaseModel):
    status: Literal["success"] = "success"
    data: dict[str, Any]


class AssistantConversationResponse(BaseModel):
    status: Literal["success"] = "success"
    data: dict[str, Any]


@router.get("/status")
async def assistant_status(
    current_user: CurrentUser = Depends(require_authenticated_user),
):
    del current_user
    key_configured = bool(settings.GROQ_API_KEY)
    sdk_available = find_spec("groq") is not None
    provider_configured = key_configured and sdk_available
    return {
        "status": "success",
        "data": {
            "ready": provider_configured,
            "provider_configured": key_configured,
            "sdk_available": sdk_available,
            "tools_configured": True,
            "tools": [
                "projects",
                "tasks",
                "my_tasks",
                "task_assignments",
                "pending_reviews",
                "project_member_search",
                "user_search",
                "task_submissions",
                "submission_reviews",
            ],
            "message": (
                "Assistant ready."
                if provider_configured
                else (
                    "Set GROQ_API_KEY on the backend to enable the assistant."
                    if not key_configured
                    else "Install backend requirements to enable the GROQ client."
                )
            ),
        },
    }


@router.get("/usage", response_model=AssistantUsageResponse)
async def assistant_usage(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    usage = await AssistantRateLimitService(db).get_usage(
        user_id=current_user.id,
        usage_date=assistant_usage_date(),
    )
    return {"status": "success", "data": usage}


@router.get("/conversations", response_model=AssistantConversationListResponse)
async def list_assistant_conversations(
    page: int = 1,
    page_size: int = 20,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    page = max(page, 1)
    page_size = min(max(page_size, 1), 50)
    data = await AssistantConversationService(db).list_conversations(
        user=current_user,
        page=page,
        page_size=page_size,
    )
    return {"status": "success", "data": data}


@router.get(
    "/conversations/{conversation_id}",
    response_model=AssistantConversationResponse,
)
async def get_assistant_conversation(
    conversation_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await AssistantConversationService(db).get_transcript(
            user=current_user,
            conversation_id=conversation_id,
        )
    except (ConversationNotFoundError, ConversationExpiredError):
        return JSONResponse(
            status_code=404,
            content={
                "status": "error",
                "code": "assistant_conversation_not_found",
                "message": "Conversation not found.",
            },
        )
    return {"status": "success", "data": data}


@router.post("/chat", response_model=AssistantChatResponse)
async def assistant_chat(
    payload: AssistantChatRequest,
    background_tasks: BackgroundTasks,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None),
    workspace_id: str | None = Header(None, alias="X-Workspace-ID"),
    rbac: RBACAppService = Depends(get_rbac_service),
    row_scope: RowScopeService = Depends(get_row_scope_service),
    workflow_service: WorkflowAppService = Depends(get_workflow_service),
    naming_service: NamingAppService = Depends(get_naming_service),
):
    message = payload.message.strip()
    if not message:
        return JSONResponse(
            status_code=422,
            content={"status": "error", "message": "Message cannot be empty."},
        )

    conversations = AssistantConversationService(db)
    rate_limits = AssistantRateLimitService(db)
    pending_actions = AssistantPendingActionService(db)
    usage_date = assistant_usage_date()
    conversation = None

    async def ensure_conversation():
        nonlocal conversation
        if conversation is None:
            conversation = await conversations.get_or_create(
                user=current_user,
                requested_workspace_id=workspace_id,
                conversation_id=payload.conversation_id,
                first_message=message,
            )
        return conversation

    async def append_turn(answer: str) -> None:
        conv = await ensure_conversation()
        await conversations.append_message(
            conversation=conv, role="user", content=message
        )
        await conversations.append_message(
            conversation=conv, role="assistant", content=answer
        )

    await pending_actions.cleanup_expired()

    if payload.confirmation_token:
        intent = _confirmation_intent(message)
        if intent in {"confirm", "cancel"}:
            try:
                conv = await ensure_conversation()
            except (
                ConversationNotFoundError,
                ConversationExpiredError,
                ConversationWorkspaceMismatchError,
            ) as exc:
                return _conversation_error(exc, payload.conversation_id)

            if not await rate_limits.reserve_message(
                user_id=current_user.id,
                usage_date=usage_date,
                limit=settings.ASSISTANT_DAILY_MESSAGE_LIMIT,
            ):
                return await _daily_limit_response(
                    rate_limits, current_user.id, usage_date
                )

            if intent == "cancel":
                cancelled = await pending_actions.cancel(
                    token=payload.confirmation_token,
                    user_id=current_user.id,
                    conversation_id=conv.id,
                )
                answer = (
                    "I cancelled the pending change."
                    if cancelled
                    else "That confirmation has expired or is no longer available."
                )
                await append_turn(answer)
                return _chat_response(answer, conv.id)

            pending = await pending_actions.consume(
                token=payload.confirmation_token,
                user_id=current_user.id,
                conversation_id=conv.id,
            )
            if pending is None:
                answer = "That confirmation has expired or is no longer available. Please ask again."
                await append_turn(answer)
                return JSONResponse(
                    status_code=409,
                    content={
                        "status": "error",
                        "code": "assistant_confirmation_invalid",
                        "message": answer,
                        "conversation_id": conv.id,
                    },
                )

            tool_name, arguments = pending
            definition = TOOL_BY_NAME.get(tool_name)
            if definition is None or not definition.mutating:
                answer = "That pending change is not available. Please ask again."
                await append_turn(answer)
                return JSONResponse(
                    status_code=409,
                    content={
                        "status": "error",
                        "code": "assistant_confirmation_invalid",
                        "message": answer,
                        "conversation_id": conv.id,
                    },
                )

            gateway = AssistantToolGateway(
                db=db,
                current_user=current_user,
                authorization=authorization,
                workspace_id=workspace_id,
                rbac=rbac,
                row_scope=row_scope,
                workflow_service=workflow_service,
                naming_service=naming_service,
                background_tasks=background_tasks,
            )
            try:
                validated = definition.args_model.model_validate(arguments)
                result = await gateway.execute(
                    tool_name,
                    validated.model_dump(mode="json", exclude_unset=True),
                )
            except ToolExecutionError as exc:
                answer = f"I couldn't complete that change: {exc}"
            except Exception as exc:
                logger.warning(
                    "Confirmed assistant action failed: %s (%s)",
                    tool_name,
                    type(exc).__name__,
                )
                answer = "I couldn't complete that change. Your permission or workspace access may have changed."
            else:
                answer = f"Done. {_result_label(result)}"
            await append_turn(answer)
            return _chat_response(answer, conv.id)

        # Any new request other than an explicit confirmation or cancellation
        # invalidates the old proposal before it is processed as a fresh turn.
        await pending_actions.cancel(
            token=payload.confirmation_token,
            user_id=current_user.id,
            conversation_id=payload.conversation_id or "",
        )

    gateway = AssistantToolGateway(
        db=db,
        current_user=current_user,
        authorization=authorization,
        workspace_id=workspace_id,
        rbac=rbac,
        row_scope=row_scope,
        workflow_service=workflow_service,
        naming_service=naming_service,
        background_tasks=background_tasks,
    )

    try:
        client = create_groq_client()
    except RuntimeError:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "code": "assistant_not_configured",
                "message": "Set GROQ_API_KEY on the backend to enable the assistant.",
                "conversation_id": payload.conversation_id or str(uuid.uuid4()),
            },
        )
    except ImportError:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "code": "assistant_dependency_missing",
                "message": "Install backend requirements and restart the API to enable the GROQ client.",
                "conversation_id": payload.conversation_id or str(uuid.uuid4()),
            },
        )

    try:
        if not await rate_limits.reserve_message(
            user_id=current_user.id,
            usage_date=usage_date,
            limit=settings.ASSISTANT_DAILY_MESSAGE_LIMIT,
        ):
            return await _daily_limit_response(
                rate_limits, current_user.id, usage_date
            )

        try:
            conv = await ensure_conversation()
        except (
            ConversationNotFoundError,
            ConversationExpiredError,
            ConversationWorkspaceMismatchError,
        ) as exc:
            await rate_limits.refund_message(
                user_id=current_user.id,
                usage_date=usage_date,
            )
            return _conversation_error(exc, payload.conversation_id)

        history = await conversations.history_for_model(conv.id)
        await conversations.append_message(
            conversation=conv, role="user", content=message
        )

        try:
            reply = await AssistantService(client).respond(
                message=message,
                history=history,
                execute_tool=gateway.execute,
                user_id=current_user.id,
            )
        except AssistantProviderRateLimitError as exc:
            await rate_limits.refund_message(
                user_id=current_user.id,
                usage_date=usage_date,
            )
            answer = "The assistant is receiving too many requests. Please try again shortly."
            await conversations.append_message(
                conversation=conv, role="assistant", content=answer
            )
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(exc.retry_after_seconds)},
                content={
                    "status": "error",
                    "code": "assistant_rate_limited",
                    "message": answer,
                    "conversation_id": conv.id,
                },
            )
        except Exception as exc:
            provider_detail = getattr(exc, "message", None)
            if not provider_detail:
                body = getattr(exc, "body", None)
                provider_error = body.get("error") if isinstance(body, dict) else None
                if isinstance(provider_error, dict):
                    provider_detail = provider_error.get("message") or provider_error.get("code")
            if provider_detail:
                provider_detail = str(provider_detail)
                if settings.GROQ_API_KEY:
                    provider_detail = provider_detail.replace(settings.GROQ_API_KEY, "[redacted]")
                provider_detail = re.sub(r"gsk_[A-Za-z0-9_-]+", "[redacted]", provider_detail)[:300]
            logger.warning(
                "GROQ assistant request failed (type=%s, status=%s, detail=%s)",
                type(exc).__name__,
                getattr(exc, "status_code", None),
                provider_detail or "unavailable",
            )
            answer = "The assistant provider is temporarily unavailable. Please try again."
            await conversations.append_message(
                conversation=conv, role="assistant", content=answer
            )
            return JSONResponse(
                status_code=502,
                content={
                    "status": "error",
                    "code": "assistant_provider_error",
                    "message": answer,
                    "conversation_id": conv.id,
                },
            )
    finally:
        close = getattr(client, "close", None)
        if close:
            try:
                result = close()
                if hasattr(result, "__await__"):
                    await result
            except Exception as exc:
                logger.warning("GROQ client shutdown failed (%s)", type(exc).__name__)

    await rate_limits.record_provider_usage(
        user_id=current_user.id,
        usage_date=usage_date,
        conversation_id=conv.id,
        usage=reply.usage,
    )

    answer_text = reply.answer
    pending_label = reply.pending_label
    if reply.pending_tool and reply.pending_arguments:
        try:
            pending_label = await gateway.describe_pending_action(
                reply.pending_tool, reply.pending_arguments
            )
        except Exception as exc:
            logger.warning(
                "Assistant pending label resolution failed: %s (%s)",
                reply.pending_tool,
                type(exc).__name__,
            )
        pending_label = pending_label or "Perform the requested change"
        answer_text = (
            f"{pending_label}? Reply 'yes' to confirm or 'cancel' to discard."
        )

    await conversations.append_message(
        conversation=conv, role="assistant", content=answer_text
    )

    data: dict[str, Any] = {
        "answer": answer_text,
        "conversation_id": conv.id,
        "usage": await rate_limits.get_usage(
            user_id=current_user.id,
            usage_date=usage_date,
        ),
        "provider_rate_limit": reply.provider_headers or None,
    }
    if reply.pending_tool and reply.pending_arguments:
        token = await pending_actions.create(
            user_id=current_user.id,
            conversation_id=conv.id,
            tool_name=reply.pending_tool,
            arguments=reply.pending_arguments,
        )
        data["confirmation_token"] = token
        data["pending_action"] = {"label": pending_label}
    return {"status": "success", "data": data}


async def _daily_limit_response(
    rate_limits: AssistantRateLimitService, user_id: str, usage_date: date
) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "status": "error",
            "code": "assistant_daily_limit",
            "message": "You have reached today's assistant message limit.",
            "data": {
                "usage": await rate_limits.get_usage(
                    user_id=user_id,
                    usage_date=usage_date,
                )
            },
        },
    )


def _conversation_error(exc: Exception, conversation_id: str | None) -> JSONResponse:
    if isinstance(exc, ConversationWorkspaceMismatchError):
        return JSONResponse(
            status_code=409,
            content={
                "status": "error",
                "code": "assistant_workspace_mismatch",
                "message": "Switch to this conversation's workspace before continuing.",
                "conversation_id": conversation_id,
                "workspace_id": exc.workspace_id,
            },
        )
    return JSONResponse(
        status_code=404,
        content={
            "status": "error",
            "code": "assistant_conversation_not_found",
            "message": "Conversation not found or expired.",
            "conversation_id": conversation_id,
        },
    )


def _chat_response(answer: str, conversation_id: str) -> dict:
    return {
        "status": "success",
        "data": {"answer": answer, "conversation_id": conversation_id},
    }


def _confirmation_intent(message: str) -> str | None:
    normalized = re.sub(r"[.!?]+$", "", message.strip().casefold())
    normalized = re.sub(r"\s+", " ", normalized)
    if normalized in {"yes", "y", "confirm", "confirmed", "approve", "approved", "go ahead"}:
        return "confirm"
    if normalized in {"no", "n", "cancel", "never mind", "nevermind", "don't", "stop"}:
        return "cancel"
    return None


def _result_label(result: Any) -> str:
    if isinstance(result, dict):
        name = (
            result.get("name")
            or result.get("title")
            or result.get("task_title")
            or result.get("project_name")
        )
        if name:
            return f"the change to {name} completed."
        if result.get("deleted"):
            return "the delete completed."
    return "the requested change completed."
