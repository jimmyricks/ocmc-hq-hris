# API Layer

**Clean Architecture Position:** Outermost layer — the HTTP boundary.

The API layer translates HTTP requests into application service calls and application results back into HTTP responses. It knows about FastAPI, Pydantic schemas, and HTTP status codes. It must **not** contain business logic.

There is no generic entity CRUD: every module has explicit routers with typed
request and response schemas. Routes not listed in `public_routes.py` require a
signed-in user (enforced in `router.py`).

---

## Contents

```
api/
├── dependencies.py         # All FastAPI Depends() factories (single source of truth for DI)
├── router.py               # Aggregates all route groups
├── public_routes.py        # Routes exempt from the authentication default
├── schemas/                # Shared Pydantic request/response models
│   ├── base.py             # ActionRequest, ActionResponse, WorkflowRequest, ListResponse
│   ├── envelope.py         # DataResponse[T], ListPage[T], DataEnvelope
│   ├── role.py             # RoleCreate, RoleUpdate
│   ├── user.py             # UserCreate, UserUpdate
│   ├── workflow.py         # Workflow request/response models
│   ├── notifications.py    # Notification inbox models
│   ├── comments.py         # Comment models
│   ├── search.py           # Search models
│   ├── user_activity.py    # User activity models
│   └── filter_clause.py    # Shared filter clause model
├── app/                    # Domain routers — one per module area
│   ├── project_tasks.py    # Projects, tasks, assignments, submissions, approvals
│   ├── payroll.py          # Payroll periods, rates, HR views (legacy reads)
│   ├── payroll_runs.py     # Payroll runs, payslips, DTR approvals
│   ├── attendance.py       # Attendance records and corrections
│   ├── departments.py      # Departments
│   ├── workspaces.py       # Workspaces, teams, memberships
│   ├── inventory.py        # Inventory items, purchase requests, receipts
│   ├── planner.py          # Planner events and bookings
│   ├── audit_ledger.py     # Audit log and ledger reads
│   ├── utils.py            # Short links, QR codes
│   └── bahandi_integration.py
├── features/               # Product feature endpoints (served under /api/features/)
│   ├── assistant.py        # In-app assistant chat
│   ├── assistant_tools.py  # Assistant tool implementations
│   ├── comments.py         # Task comments
│   ├── search.py           # Global search
│   ├── tags.py             # Record tags
│   ├── user_activity.py    # User activity feed
│   ├── user_settings.py    # Per-user settings
│   ├── reports/            # Reporting system
│   ├── reports_registry.py
│   └── notifications/
│       └── inbox.py        # Notification inbox
└── system/                 # Infrastructure / admin endpoints
    ├── auth.py             # POST /login, POST /logout, token refresh
    ├── meta.py             # Navigation and permission metadata for the client
    ├── profile.py          # GET /me, PUT /me, POST /change-password
    ├── users.py            # User-facing user routes
    ├── health.py           # GET /health
    ├── version.py          # GET /version
    ├── feature_flags.py    # GET feature flag states
    ├── audit_log.py        # GET audit log
    ├── branding_settings.py# GET/PUT branding
    ├── setup.py            # POST first-run setup
    ├── workflow/           # Workflow engine package
    │   ├── definitions.py  # Workflow, state, and action CRUD
    │   ├── instances.py    # State links and layout
    │   ├── transitions.py  # Transition lookup and CRUD
    │   ├── tasks.py        # Task-scoped progress and transition routes
    │   └── common.py       # Shared scope helpers
    └── admin/
        ├── users.py        # User CRUD
        ├── roles.py        # Role CRUD
        ├── permissions.py  # Permission matrix
        ├── api_keys.py     # API key management
        ├── sessions.py     # Active session management
        └── ordering.py     # Module / entity ordering
```

`api/services/` contains only `email.py`, a thin re-export used by older call
sites. New code imports the real services directly.

---

## Dependency Injection (`dependencies.py`)

This file is the **single wiring point** for the entire application. Every route receives services through `Depends()` — never via direct instantiation.

```python
# api/dependencies.py
def get_rbac_service(
    db: AsyncSession = Depends(get_db),
) -> RBACAppService:
    auth_repo = AuthRepository(db)
    return RBACAppService(auth_repo)
```

**Using a service in a route:**

```python
from app.api.dependencies import get_rbac_service
from app.application.services.access_control.rbac_service import RBACAppService

@router.get("/my-endpoint")
async def my_endpoint(
    svc: RBACAppService = Depends(get_rbac_service),
    current_user: CurrentUser = Depends(get_current_user_from_token),
):
    return await svc.check(...)
```

Module routers may also build services from `Depends(get_db)` directly when no
shared factory exists.

---

## Router Groups (`router.py`)

Routes are grouped by concern and assembled in `router.py`:

| Group     | Prefix            | Description                                              |
| --------- | ----------------- | -------------------------------------------------------- |
| `SYSTEM`  | `/api/*`          | Auth, meta, workflow, admin, health, version             |
| `SERVICE` | `/api/*`          | Shared service shims (email)                             |
| `APP`     | `/api/*`          | Domain routers: project_tasks, payroll, inventory, etc.  |
| `FEATURE` | `/api/features/*` | Product features (search, comments, assistant, reports)  |

After assembly, `_require_authentication_by_default` adds
`require_authenticated_user` to every route except those in
`public_routes.py`.

---

## Writing a New Route

1. **Put the router in the right place** — `app/` for a domain module, `features/` for a cross-cutting feature, `system/` for infrastructure
2. **Declare request and response models** — use the shared envelopes (`DataResponse[T]`, `ListPage[T]`) from `api/schemas/envelope.py`
3. **Use `Depends()`** for the DB session and services — never instantiate infrastructure in route handlers
4. **Keep route handlers thin** — validate input, call one service function, return the schema
5. **Register the router** in the matching `*_ROUTE_MODULES` list in `router.py`

```python
# api/app/my_module.py
"""
API Layer: My Module
Clean Architecture Layer: API
Responsibility: HTTP endpoints for my module. Delegates to module services.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.envelope import DataResponse
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user_from_token
from app.modules.my_module import services, schemas

router = APIRouter(prefix="/my-module", tags=["my-module"])

@router.get("/items", response_model=DataResponse[list[schemas.ItemRead]])
async def list_items(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
):
    return await services.list_items(db, current_user)
```

Then in `router.py`:

```python
APP_ROUTE_MODULES = [
    ...,
    "app.api.app.my_module",
]
```

---

## Authentication

All protected routes use `get_current_user_from_token`:

```python
from app.core.security import CurrentUser, get_current_user_from_token

@router.post("/my-endpoint")
async def protected(current_user: CurrentUser = Depends(get_current_user_from_token)):
    if not is_system_admin_user(current_user):
        raise ForbiddenError("Administrator only")
```

For admin-only endpoints, use `is_system_admin_user(current_user)`: the Administrator role or a superuser. Permission checks use `require_permission` from `app.core.permissions`.

---

## Rules for This Layer

| Rule                                        | Detail                                                                            |
| ------------------------------------------- | --------------------------------------------------------------------------------- |
| **No business logic in route handlers**     | Handlers call one service method and return; never write `if/else` business rules |
| **No direct DB queries**                    | Always call a service; never use `db.execute(select(...))` in route files         |
| **All DI via `dependencies.py`**            | Never import and call infrastructure classes from routes                          |
| **Thin handlers**                           | A route handler should be ≤ 10 lines                                              |
| **Schemas own validation**                  | Use Pydantic models for all request body validation                               |
| **Error handling via `@handle_api_errors`** | Use the decorator; do not write try/except in handlers                            |
| **Auth by default**                         | New routes are authenticated unless added to `public_routes.py`                   |
