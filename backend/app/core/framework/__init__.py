"""
Core Framework - Public API
===========================

Foundation models shared by all modules: auth, infrastructure logs, ordering, and workflow.

Examples:
    >>> from app.core.framework import User, Role, EntityPermission
    >>> from app.core.framework import ErrorLog, AuditLog
    >>> from app.core.framework.schemas import UserCreate, RoleUpdate
"""
from app.core.framework.models.auth import (
    User,
    Role,
    EntityPermission,
    user_roles,
)
from app.core.framework.models.infrastructure import (
    ErrorLog,
    AuditLog,
    EmailLog,
    NotificationSubscription,
    ScheduledJobLog,
    WorkflowLedger,
    UserActivity,
)
from app.core.framework.models.ordering import (
    ModuleOrder,
    EntityOrder,
)
from app.core.framework.models.workflow import Workflow
from app.core.framework.models.workflow_state import WorkflowState, generate_slug
from app.core.framework.models.workflow_action import WorkflowAction
from app.core.framework.models.workflow_state_link import WorkflowStateLink
from app.core.framework.models.workflow_transition import WorkflowTransition

__version__ = "1.0.0"
__all__ = [
    "__version__",
    "User",
    "Role",
    "EntityPermission",
    "user_roles",
    "ErrorLog",
    "AuditLog",
    "EmailLog",
    "NotificationSubscription",
    "ScheduledJobLog",
    "WorkflowLedger",
    "UserActivity",
    "ModuleOrder",
    "EntityOrder",
    "WorkflowState",
    "WorkflowAction",
    "Workflow",
    "WorkflowStateLink",
    "WorkflowTransition",
    "generate_slug",
]
