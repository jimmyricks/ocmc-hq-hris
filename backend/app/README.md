# OC HQ Backend — Architecture Guide

> **For new developers:** Read this document first, then navigate to the layer README that matches your task.

This backend follows **Clean Architecture** with SOLID principles. All code lives in one of six layers, each with a strict responsibility. Layers depend inward only — outer layers know about inner ones, never the reverse.

---

## Layer Map

```
┌─────────────────────────────────────────────────────┐
│  API Layer          (api/)                          │  ← HTTP boundary, FastAPI routes
├─────────────────────────────────────────────────────┤
│  Modules Layer      (modules/)                      │  ← Domain feature units
├─────────────────────────────────────────────────────┤
│  Application Layer  (application/)                  │  ← Use-case orchestration
├─────────────────────────────────────────────────────┤
│  Infrastructure Layer (infrastructure/)             │  ← DB, email, storage, scheduler
├─────────────────────────────────────────────────────┤
│  Core Layer         (core/)                         │  ← Config, security, framework
├─────────────────────────────────────────────────────┤
│  Domain Layer       (domain/)                       │  ← Pure Python: protocols, exceptions
└─────────────────────────────────────────────────────┘
```

**Dependency Rule:** `API → Application → Infrastructure → Domain`. Domain has zero external imports. Infrastructure never imports from Application.

---

## Directory Structure

```
backend/app/
├── README.md               ← You are here
│
├── main.py                 # FastAPI app factory, lifespan, middleware
│
├── domain/                 # LAYER 1 — Innermost layer
│   ├── README.md
│   ├── exceptions.py       # Business exception hierarchy
│   ├── constants/          # Shared domain constants
│   └── protocols/          # Typed Protocol interfaces (dependency inversion)
│
├── core/                   # LAYER 2 — Foundation (config, security, ORM base)
│   ├── README.md
│   ├── config.py           # Pydantic settings from env
│   ├── database.py         # SQLAlchemy async engine + session
│   ├── security.py         # JWT auth, password hashing, CurrentUser
│   ├── permissions.py      # Permission map and effective_permissions()
│   ├── roles.py            # Role codes
│   ├── navigation.py       # Sidebar/navigation items
│   ├── base_model.py       # ORM base with id/created_at/updated_at
│   ├── exceptions.py       # HTTP exception wrappers (404, 400, 403…)
│   ├── error_handlers.py   # @handle_api_errors decorator
│   ├── feature_flags.py    # Runtime feature toggles
│   ├── loader.py           # Dynamic module import
│   ├── sanitization.py     # XSS string cleaning
│   ├── seed.py             # Seed facade
│   ├── serialization.py    # record_to_dict
│   ├── framework/          # Core entity models (User, Role, Workflow…)
│   └── seeds/              # Idempotent DB seeders
│
├── infrastructure/         # LAYER 3 — External adapters
│   ├── README.md
│   ├── cache/              # TTLCache, PermissionCache
│   ├── database/           # SQLAlchemy repos + UoW + query helpers
│   │   └── repositories/   # Explicit repositories
│   ├── email/              # SmtpEmailService, notification_factory
│   ├── events/             # DomainEventBus
│   ├── logging/            # email_logger, job_logger
│   ├── rate_limit.py       # slowapi Limiter singleton
│   ├── scheduler/          # APScheduler adapter
│   ├── settings/           # BrandingStore (JSON file)
│   └── storage/            # LocalStorage / S3 (pluggable)
│
├── application/            # LAYER 4 — Use-case orchestration
│   ├── README.md
│   ├── docs/               # Per-service documentation
│   ├── dto.py              # PaginatedResult, ActionResult
│   ├── hooks/              # @before_save, @after_save, @workflow registry
│   ├── email_notifications/ # Event catalog + dispatcher
│   ├── utils/              # Shared doc helpers (get_id, get_attr…)
│   └── services/
│       ├── access_control/            # RBACAppService, RowScopeService
│       ├── branding_service.py        # Branding (logo, org name)
│       ├── comments/                  # Task comment service
│       ├── dashboards/                # DashboardOrchestrator
│       ├── documents/                 # NamingAppService (ID series)
│       ├── integrations/              # Audit, error logging
│       ├── notifications/             # Email + Socket.IO notification services
│       ├── scheduling/                # SchedulerAppService, AppInitializationService
│       ├── search/                    # Search service
│       ├── user_activity/             # User activity service
│       ├── setup_service.py           # First-run initialization
│       ├── user_settings_service.py   # Per-user settings
│       └── workflows/                 # WorkflowAppService, progress, transitions
│
├── modules/                # LAYER 5 — Domain feature units
│   ├── assistant/          # In-app assistant
│   ├── collaboration_audit/ # Comments, notifications, audit log, ledger
│   ├── identity_hr/        # Users-facing HR: departments, attendance
│   ├── inventory/          # Inventory and purchasing
│   ├── payroll/            # Payroll periods, runs, payslips, DTR
│   ├── project_tasks/      # Projects, tasks, assignments, submissions
│   ├── utils/              # Short links, QR codes
│   └── workspaces/         # Workspaces, teams, planner
│
├── api/                    # LAYER 6 — HTTP boundary
│   ├── README.md
│   ├── dependencies.py     # All FastAPI Depends() factories
│   ├── router.py           # Route group consolidation
│   ├── public_routes.py    # Routes exempt from the auth default
│   ├── app/                # Domain routers (project_tasks, payroll, …)
│   ├── features/           # Product features (search, comments, reports…)
│   ├── schemas/            # Shared Pydantic request/response models
│   ├── services/           # Shared service shims
│   └── system/             # Admin & infrastructure endpoints
│
├── schemas/                # Shared schema re-exports
│
└── templates/              # Jinja2 email templates
```

Each module under `modules/` owns its SQLAlchemy models (`models/`), Pydantic
v2 schemas (`schemas.py`), services, hooks, and catalog data. Routers are thin
and live under `api/`; they are mounted in `api/router.py`.

---

## Dependency Injection Pattern

All services are wired at the API boundary via `api/dependencies.py`. No service instantiates its own dependencies.

```python
# api/dependencies.py
async def get_rbac_service(
    db: AsyncSession = Depends(get_db),
) -> RBACAppService:
    auth_repo = AuthRepository(db)
    return RBACAppService(auth_repo)
```

Routes receive fully wired services via `Depends()`. Services never know where their dependencies come from.

---

## Hook System

Business rules that react to record saves and workflow transitions are registered as hooks — not hardcoded in routes.

```python
# modules/project_tasks/hooks.py
from app.application.hooks.registry import hook_registry

@hook_registry.before_save("task")
async def validate_task(ctx: SaveContext):
    ...

@hook_registry.workflow("task")
async def on_task_approved(ctx: WorkflowContext):
    ...
```

Hooks are auto-discovered by the module loader on startup.

---

## Adding a New Entity

SQLAlchemy models + Alembic are the source of truth for schema:

```bash
# 1. Write the model in app/modules/<module>/models/<entity>.py
# 2. Generate + apply the migration
cd backend
DATABASE_URL=postgresql+asyncpg://localhost:5432/<db> .venv/bin/alembic revision --autogenerate -m "add my_entity"
DATABASE_URL=postgresql+asyncpg://localhost:5432/<db> .venv/bin/alembic upgrade head

# 3. Add hand-written Pydantic v2 schemas (Create/Update/Read) in the module's schemas.py
# 4. Add service functions with permission and row-scope checks
# 5. Add a thin router and mount it in api/router.py
# 6. Regenerate the frontend types: cd frontend && npm run gen:api
# 7. Add a typed client in frontend/src/lib/api/<module>.ts
```

There is no metadata layer: no entity JSON, no registry, no generic CRUD
routes. See `docs/DEVIN.md` for the architecture rules.

---

## Layer READMEs

Each layer has its own README with conventions, rules, and examples:

| Layer          | README                                               |
| -------------- | ---------------------------------------------------- |
| Domain         | [domain/README.md](domain/README.md)                 |
| Core           | [core/README.md](core/README.md)                     |
| Infrastructure | [infrastructure/README.md](infrastructure/README.md) |
| Application    | [application/README.md](application/README.md)       |
| API            | [api/README.md](api/README.md)                       |

---

## Key Rules (Quick Reference)

| Rule                                  | Detail                                                                                                               |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| **No infrastructure in application**  | Application services receive repos/services via constructor injection, never import them directly                    |
| **No application in infrastructure**  | Infrastructure adapters never import application services                                                            |
| **Domain has zero imports**           | `domain/` contains only `typing`, `dataclasses`, `abc`                                                               |
| **All DB access via repositories**    | Never write SQLAlchemy queries outside `infrastructure/database/repositories/`                                       |
| **All DI wired in `dependencies.py`** | Routes never instantiate services; always use `Depends()`                                                            |
| **Hooks over if/elif**                | Business logic on save/workflow must use the hook registry                                                           |
| **One source of truth for utilities** | Shared doc helpers live in `application/utils/doc_utils.py` only                                                     |
| **Explicit routes**                   | One router per module with typed schemas; no generic entity endpoints                                                |
