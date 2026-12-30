from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Boolean,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.base_model import BaseModel


class Task(BaseModel):
    """Task entity model."""
    __tablename__ = "task"
    __table_args__ = (
        CheckConstraint(
            "workspace_id IS NULL OR project_id IS NOT NULL",
            name="ck_task_workspace_requires_project",
        ),
        CheckConstraint(
            "artist_portal_kind IS NULL OR artist_portal_kind IN ('song', 'milestone')",
            name="ck_task_artist_portal_kind",
        ),
        CheckConstraint(
            "integration_kind IS NULL OR integration_kind = 'press_release'",
            name="ck_task_integration_kind",
        ),
        ForeignKeyConstraint(
            ["project_id", "workspace_id"],
            ["project.id", "project.workspace_id"],
            name="fk_task_project_workspace",
            onupdate="CASCADE",
        ),
        Index("ix_task_workspace_id", "workspace_id"),
        Index("ix_task_project_id", "project_id"),
        Index("ix_task_task_type_id", "task_type_id"),
        Index("ix_task_status", "status"),
        Index("ix_task_due_date", "due_date"),
        Index("ix_task_parent_task_id", "parent_task_id"),
    )

    project_id: Mapped[str] = mapped_column(String(50), ForeignKey("project.id"), nullable=True, default=None)
    parent_task_id: Mapped[str | None] = mapped_column(
        String(50),
        ForeignKey("task.id", name="fk_task_parent_task"),
        nullable=True,
        default=None,
    )
    workspace_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("workspace.id", name="fk_task_workspace"),
        nullable=True,
        default=None,
    )
    task_type_id: Mapped[str] = mapped_column(String(50), ForeignKey("task_type.id"), nullable=True, default=None)
    category_id: Mapped[str] = mapped_column(String(50), ForeignKey("task_category.id"), nullable=True, default=None)
    title: Mapped[str] = mapped_column(String(255), nullable=True, default=None)
    description: Mapped[str] = mapped_column(Text, nullable=True, default=None)
    priority: Mapped[str] = mapped_column(String(100), nullable=True, default="medium")
    status: Mapped[str] = mapped_column(String(100), nullable=True, default="draft")
    due_date: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
    artist_portal_kind: Mapped[str | None] = mapped_column(String(30), nullable=True)
    public_summary: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    integration_kind: Mapped[str | None] = mapped_column(String(30), nullable=True)
    pay_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    deliverable_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payroll_period_id: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("payroll_period.id"), nullable=True, index=True
    )
    payslip_id: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("payslips.id"), nullable=True, index=True
    )

    @property
    def workflow_state(self) -> str | None:
        """Workflow state is the task status (single field)."""
        return self.status

    @property
    def payroll_locked(self) -> bool:
        """A task attached to a payroll period cannot be edited or re-assigned."""
        return self.payroll_period_id is not None
