# Core Layer

**Clean Architecture Position:** Layer 2 — Foundation. Provides framework wiring that all other layers depend on.

The core layer contains the application's load-bearing infrastructure: settings, database connection, security, ORM base class, and the framework package that bootstraps core entities (User, Role, Workflow). It sits between domain (pure Python) and infrastructure (external adapters).

---

## Contents

```
core/
├── config.py           # Pydantic settings, loaded once at startup
├── database.py         # SQLAlchemy async engine, session factory, get_db()
├── security.py         # JWT validation, password hashing, CurrentUser, get_password_hash()
├── permissions.py      # Permission map and effective_permissions()
├── roles.py            # Role codes
├── navigation.py       # Sidebar / navigation items
├── base_model.py       # BaseModel ORM class (id, created_at, updated_at)
├── exceptions.py       # HTTP exception classes (404, 400, 403, 409, 500)
├── error_handlers.py   # @handle_api_errors decorator, safe_dict_response()
├── feature_flags.py    # is_po_enabled(), PO_ENTITIES constant
├── loader.py           # load_modules() — dynamic import of all modules
├── sanitization.py     # sanitize_string(), sanitize_dict() (XSS prevention)
├── seed.py             # run_seeds() facade
├── serialization.py    # record_to_dict() — model → plain dict
├── framework/
│   ├── __init__.py     # Public API: User, Role, AuditLog, ErrorLog, Workflow…
│   ├── models/         # SQLAlchemy models: User, Role, WorkflowState, etc.
│   └── schemas/        # Pydantic schemas for framework entities
└── seeds/
    ├── __init__.py     # run_all_seeds() — ordered orchestrator
    ├── roles.py        # RoleCode values: administrator, project_manager, hr, employee, technician, viewer
    ├── permissions.py  # RBAC permission matrix
    ├── workflow_states.py  # Workflow states with Nuxt UI color codes
    ├── workflow_actions.py # Action verbs (Approve, Reject, Submit…)
    ├── workflows.py    # Entity workflow configurations
    ├── task_types.py   # Default task types
    ├── workspaces.py   # Default workspace
    └── users.py        # Superadmin creation
```

---

## Config (`config.py`)

Settings are loaded once via Pydantic's `BaseSettings`. All environment variables are typed and defaulted.

```python
from app.core.config import settings

# Access config anywhere
db_url = settings.DATABASE_URL
smtp_host = settings.SMTP_HOST
debug_mode = settings.DEBUG
```

**Key settings:**

| Setting                   | Default  | Description                           |
| ------------------------- | -------- | ------------------------------------- |
| `DATABASE_URL`            | required | PostgreSQL async URL                  |
| `SECRET_KEY`              | required | JWT signing key                       |
| `PURCHASE_ORDER_ENABLED`  | `True`   | Feature flag for PO module            |
| `RUN_SEEDS`               | `True`   | Run idempotent seeds on startup       |
| `STORAGE_BACKEND`         | `local`  | `local` or `s3`                       |
| `SMTP_HOST` / `SMTP_PORT` | optional | Email sending config                  |
| `DEVELOPER_MODE`          | `False`  | Allow editing core framework entities |

---

## Database (`database.py`)

Sets up the async SQLAlchemy engine. Use `get_db()` as a FastAPI dependency for per-request sessions.

```python
# In route handlers (via Depends)
from app.core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

async def my_route(db: AsyncSession = Depends(get_db)):
    ...
```

**Never use `async_session_maker` directly in routes.** Reserve it for non-request contexts (scheduled jobs, seeds, CLI).

---

## Security (`security.py`)

Handles JWT decoding and the `CurrentUser` dataclass. All protected routes use `get_current_user_from_token`.

```python
from app.core.security import CurrentUser, get_current_user_from_token
from fastapi import Depends

async def protected_route(current_user: CurrentUser = Depends(get_current_user_from_token)):
    print(current_user.id, current_user.roles, current_user.is_superuser)
```

**`CurrentUser` fields:** `id`, `username`, `roles` (role codes), `role_ids`, `employee_id`, `is_superuser`, `session_id`. See `docs/auth/README.md`.

Password hashing is delegated to `infrastructure/auth/password_service.py`. `core/security.py` only handles token validation.

---

## Base Model (`base_model.py`)

All SQLAlchemy models inherit from `BaseModel`. Do not use SQLAlchemy's `Base` directly.

```python
from app.core.base_model import BaseModel

class WorkOrder(BaseModel):
    __tablename__ = "work_order"
    title = Column(String)
    status = Column(String, default="Draft")
```

**Auto-provided columns:** `id` (String PK), `created_at` (DateTime), `updated_at` (DateTime auto-updated).

---

## HTTP Exceptions (`exceptions.py`)

Map domain exceptions to HTTP responses. Used in `api/` error handling.

| Class                 | HTTP Status |
| --------------------- | ----------- |
| `NotFoundError`       | 404         |
| `BadRequestError`     | 400         |
| `UnauthorizedError`   | 401         |
| `ForbiddenError`      | 403         |
| `ConflictError`       | 409         |
| `InternalServerError` | 500         |

```python
from app.core.exceptions import NotFoundError, ForbiddenError

raise NotFoundError("Work order not found")
raise ForbiddenError("You do not have permission to approve this")
```

---

## Error Handlers (`error_handlers.py`)

The `@handle_api_errors` decorator automatically converts domain exceptions to HTTP responses.

```python
from app.core.error_handlers import handle_api_errors

@router.post("/items")
@handle_api_errors
async def create_item(...):
    # DomainException subclasses become 4xx responses
    # Uncaught exceptions become 500
    ...
```

---

## Feature Flags (`feature_flags.py`)

Toggles feature availability at runtime based on environment variables.

```python
from app.core.feature_flags import is_po_enabled, PO_ENTITIES

if is_po_enabled():
    # Purchase Order module is active
    ...
```

Currently exposed to the client as `purchase_order_enabled` in the boot payload.

---

## Framework (`framework/`)

The framework package contains the core entity models that ship with the system: auth (User, Role, permissions, sessions, API keys), infrastructure logs (ErrorLog, AuditLog, EmailLog, ScheduledJobLog, WorkflowLedger, UserActivity), ordering (ModuleOrder, EntityOrder), user settings, and the workflow engine models (Workflow, WorkflowState, WorkflowAction, WorkflowTransition, WorkflowStateLink). See `framework/__init__.py` for the public API and `MODULE_DEVELOPER_GUIDE.md` for usage.

| Model              | Table                  | Purpose                        |
| ------------------ | ---------------------- | ------------------------------ |
| `User`             | `core_users`           | System users                   |
| `Role`             | `core_roles`           | RBAC roles                     |
| `EntityPermission` | `core_entity_permissions` | Role → Entity → Action matrix |
| `WorkflowState`    | `core_workflow_states` | All possible document states   |
| `WorkflowAction`   | `core_workflow_actions` | All possible workflow verbs   |
| `Workflow`         | `core_workflows`       | Entity workflow configurations |
| `AuditLog`         | `core_audit_log`       | Record of all mutations        |
| `ErrorLog`         | `core_error_log`       | Application error log          |

---

## Seeds (`seeds/`)

Seeders populate the database with required reference data. All seeders are **idempotent** — safe to run repeatedly.

Execution order (enforced by `run_all_seeds()`):

1. Workspaces
2. Roles
3. Entity permissions
4. Task types
5. Workflow states
6. Workflow actions
7. Workflows (core + inventory)

```python
# Seeds run automatically on startup if RUN_SEEDS=True (see main.py)
# To run manually:
async with async_session_maker() as db:
    await run_seeds(db)
```

---

## Rules for This Layer

| Rule                                   | Detail                                                       |
| -------------------------------------- | ------------------------------------------------------------ |
| **No business logic**                  | Core is infrastructure, not domain logic                     |
| **Config is read-only at runtime**     | Never mutate `settings` after startup                        |
| **Framework models are protected**     | Do not add business logic methods to core models             |
| **Seeds must be idempotent**           | Use `get_or_create` patterns; never `INSERT` without a check |
| **Serialization is presentation-free** | `record_to_dict()` should not apply display formatting       |
