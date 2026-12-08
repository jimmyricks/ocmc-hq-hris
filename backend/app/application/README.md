# Application Layer

**Clean Architecture Position:** Layer 4 — Use-case orchestration. The "brain" of the system.

The application layer coordinates business workflows. It receives intent (from API routes or hooks), calls repositories and services, enforces business rules, and returns results. It has no knowledge of HTTP, SQL, or SMTP — only domain protocols.

**Import rule:** Application services depend on domain protocols and other application services. They **never** import concrete infrastructure classes directly. All infrastructure is injected through constructors.

---

## Contents

```
application/
├── dto.py                       # Shared data transfer objects
├── docs/                        # Per-service documentation
├── hooks/
│   ├── context.py               # SaveContext, WorkflowContext, HookContext
│   └── registry.py              # @before_save, @after_save, @workflow decorators
├── email_notifications/
│   ├── catalog.py               # Notification catalog entries
│   ├── dispatcher.py            # EmailNotificationDispatcher
│   ├── document_notify.py       # Record-triggered email routing
│   └── task_assignment.py       # Task assignment notifications
├── utils/
│   └── doc_utils.py             # Shared document helper functions
└── services/
    ├── access_control/
    │   ├── rbac_service.py      # RBACAppService — permission checking
    │   └── row_scope_service.py # RowScopeService — record visibility
    ├── assistant_service.py         # Assistant orchestration
    ├── assistant_conversation_service.py
    ├── assistant_pending_action_service.py
    ├── assistant_rate_limit_service.py
    ├── branding_service.py          # Org branding (logo, org name)
    ├── setup_service.py             # First-run system initialization
    ├── user_settings_service.py     # Per-user settings
    ├── comments/
    │   └── comment_service.py       # Task comments
    ├── dashboards/
    │   ├── orchestrator.py          # DashboardOrchestrator — assembly & coordination
    │   ├── config.py                # DashboardConfigProvider — configuration
    │   ├── stats_calculator.py      # Pure variation calculation functions
    │   ├── widget_handlers.py       # Strategy-pattern widget handlers
    │   ├── widget_fetcher.py        # Parallel widget data fetching
    │   └── domain_services.py       # Per-domain dashboard services
    ├── documents/
    │   └── naming_service.py        # NamingAppService — ID series (WO-001, PR-002…)
    ├── integrations/
    │   ├── audit.py                 # Audit log writer
    │   └── error_logger.py          # Application error persistence
    ├── notifications/
    │   ├── email_notification_service.py         # Sends notifications by subscription
    │   ├── notification_subscription_service.py  # Manages user subscriptions
    │   └── socketio.py              # Real-time Socket.IO manager
    ├── scheduling/
    │   ├── scheduler.py             # SchedulerAppService (job registration)
    │   ├── job_registry.py
    │   └── app_initialization_service.py  # Wires scheduler on app startup
    ├── search/
    │   └── search_service.py        # Explicit search across modules
    ├── user_activity/
    │   └── user_activity_service.py # User activity feed
    └── workflows/
        ├── workflow_service.py            # WorkflowAppService (state transitions)
        ├── workflow_progress_service.py   # WorkflowProgressService (progress trees)
        ├── workflow_ledger_service.py     # Workflow ledger entries
        └── transition_service.py          # Shared transition execution
```

Most domain behavior lives in `app/modules/<module>/services.py` instead; the
services here are cross-module or framework-level.

---

## DTOs (`dto.py`)

Data objects passed between layers and returned to the API.

```python
from app.application.dto import PaginatedResult, ActionResult

# PaginatedResult — for list endpoints
result = PaginatedResult(data=[...], total=42, page=1, page_size=20)

# ActionResult — for mutation endpoints
result = ActionResult(status="success", message="Task created", data=record)
result = ActionResult(status="error", message="Validation failed", errors={"title": "Required"})
```

---

## Hook System (`hooks/`)

Hooks let modules react to save and workflow events without modifying shared code (Open/Closed Principle). Module hook modules (e.g. `modules/project_tasks/hooks.py`) are auto-discovered at startup.

### Context Objects (`context.py`)

| Context           | Available In                  | Key Fields                                                        |
| ----------------- | ----------------------------- | ----------------------------------------------------------------- |
| `SaveContext`     | `@before_save`, `@after_save` | `db`, `user`, `entity`, `action` (`create`/`update`), `doc`       |
| `WorkflowContext` | `@workflow`                   | `db`, `user`, `entity`, `doc`, `action`, `from_state`, `to_state` |

### Registering Hooks (`registry.py`)

```python
from app.application.hooks.registry import hook_registry
from app.application.hooks.context import SaveContext, WorkflowContext

# Run before any 'task' is saved
@hook_registry.before_save("task")
async def set_task_defaults(ctx: SaveContext) -> None:
    if ctx.action == "create" and not ctx.doc.get("status"):
        ctx.doc["status"] = "draft"

# Run when a task transitions via "approve"
@hook_registry.workflow("task", action="approve")
async def notify_on_approval(ctx: WorkflowContext) -> None:
    ...
```

Hooks accept a `priority` keyword (default `0`). Higher priority runs first.

---

## Email Notifications (`email_notifications/`)

### Catalog (`catalog.py`)

The catalog maps `(entity_type, event)` pairs to notification entries. `catalog_id_for_routing` resolves the catalog id used for dispatch.

### Dispatching (`dispatcher.py`)

```python
from app.application.email_notifications.dispatcher import EmailNotificationDispatcher

# Injected via api/dependencies.py
await dispatcher.notify("<catalog_id>", record={...})
```

---

## Shared Utilities (`utils/doc_utils.py`)

Helper functions for working with records interchangeably. Import from here — do not copy-paste into module files.

```python
from app.application.utils.doc_utils import (
    get_id, get_attr, get_user_id, to_float, to_int,
    display_label, fmt_qty, format_state_label, normalize_state, states_match,
)

record_id = get_id(doc)                                # Works with model instance or dict
qty = to_float(doc.get("quantity"))                    # "1.50" → 1.5, None → 0.0
label = display_label(doc.get("name"), doc.get("id"))  # First non-empty value
qty_str = fmt_qty(1.5000)                              # "1.5" (trims trailing zeros)
state = normalize_state("In Progress")                 # "in_progress"
```

---

## Workflow Services (`services/workflows/`)

```python
from app.application.services.workflows.workflow_service import WorkflowAppService

svc = WorkflowAppService(workflow_repo=workflow_repo)
actions = await svc.get_available_actions(...)
```

Task-scoped transitions go through `transition_service.run_transition`, which
enforces row scope and the workflow's allowed roles before applying the state
change.

---

## Rules for This Layer

| Rule                                   | Detail                                                                                                             |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| **No direct infrastructure imports**   | All infrastructure is injected — never `from app.infrastructure.database import ...` in a service                  |
| **No SQLAlchemy queries**              | Use repository protocols, not raw `select()`                                                                       |
| **No FastAPI**                         | Services must not import `Request`, `Response`, `Depends`, or any FastAPI construct                                |
| **One responsibility per service**     | A service does one thing — not CRUD and transitions and notifications together                                     |
| **Hooks over conditionals**            | Cross-cutting behavior (notifications, validation, child record creation) belongs in hooks, not in service methods |
| **Shared utilities in `doc_utils.py`** | Do not define `_get_id`, `_get_attr`, or similar helpers inline in module files                                    |
