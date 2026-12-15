"""Project-task scheduled job registration."""

from app.application.services.scheduling.job_registry import job_registry
from app.modules.project_tasks.jobs import send_task_deadline_reminders


def register_hooks() -> None:
    job_registry.register(
        "send_task_deadline_reminders",
        send_task_deadline_reminders,
        cron_expression="*/5 * * * *",
        description="Send task deadline reminders to active assignees",
        enabled=True,
        replace_existing=True,
    )
