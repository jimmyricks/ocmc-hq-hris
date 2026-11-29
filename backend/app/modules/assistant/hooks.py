"""Scheduled cleanup registration for assistant conversations."""
from app.application.services.assistant_conversation_service import (
    cleanup_expired_assistant_conversations,
)
from app.application.services.scheduling.job_registry import job_registry


def register_hooks() -> None:
    job_registry.register(
        "assistant_conversation_cleanup",
        cleanup_expired_assistant_conversations,
        cron_expression="hourly",
        description="Delete assistant conversations inactive for seven days",
        enabled=True,
        replace_existing=True,
    )
