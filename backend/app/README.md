# EAM Backend — Architecture Guide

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
├── forge.py                # Legacy forge CLI (removed in migration Phase 3)
│
├── domain/                 # LAYER 1 — Innermost layer
│   ├── README.md
│   ├── exceptions.py       # Business exception hierarchy
│   └── protocols/          # 15 typed Protocol interfaces (dependency inversion)
│
├── core/                   # LAYER 2 — Foundation (config, security, ORM base)
│   ├── README.md
│   ├── config.py           # Pydantic settings from env
│   ├── database.py         # SQLAlchemy async engine + session
│   ├── security.py         # JWT auth, CurrentUser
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
│   ├── auth/               # JWTService, PasswordService
│   ├── cache/              # TTLCache, PermissionCache
│   ├── database/           # SQLAlchemy repos + UoW
│   │   └── repositories/   # 11 repositories
│   ├── email/              # SmtpEmailService, notification_factory
│   ├── events/             # DomainEventBus
│   ├── logging/            # email_logger, job_logger
│   ├── print/              # Print assemblers (WO, PR, PO, Incident)
│   ├── scheduler/          # APScheduler adapter
│   ├── settings/           # BrandingStore (JSON file)
│   └── storage/            # LocalStorage / S3 (pluggable)
│
├── application/            # LAYER 4 — Use-case orchestration
│   ├── README.md
│   ├── dto.py              # PaginatedResult, ActionResult
│   ├── hooks/              # @before_save, @after_save, @workflow registry
│   ├── email_notifications/ # Event catalog + dispatcher
│   ├── utils/              # Shared doc helpers (get_id, get_attr…)
│   └── services/
│       ├── entity_service.py          # Generic CRUD orchestrator
│       ├── base_entity_api.py         # Base class for per-entity APIs
│       ├── branding_service.py        # Branding (logo, org name)
│       ├── fetch_from_service.py      # Link field title resolution
│       ├── tree_service.py            # Hierarchical data
│       ├── setup_service.py           # First-run initialization
│       ├── import_export_service.py   # CSV import/export
│       ├── access_control/            # RBACAppService
│       ├── auth/                      # AuthAppService
│       ├── dashboards/                # DashboardOrchestrator (6 modules)
│       ├── documents/                 # Document ops (14 files)
│       ├── integrations/              # Audit, error logging, import/export
│       ├── maintenance/               # MaintenanceJobService, constants
│       ├── notifications/             # Email + Socket.IO notification services
│       ├── scheduling/                # SchedulerAppService, AppInitializationService
│       └── workflows/                 # WorkflowAppService, WorkflowProgressService
│
├── modules/                # LAYER 5 — Domain feature units
│   ├── README.md
│   ├── core_eam/           # Reference data (Site, Dept, User…)
│   ├── maintenance_mgmt/   # Work Orders, PM Plans, Checklists
│   ├── purchasing_stores/  # PO, PR, Inventory, Stores
│   └── work_mgmt/          # Work Management
│
├── api/                    # LAYER 6 — HTTP boundary
│   ├── README.md
│   ├── dependencies.py     # All FastAPI Depends() factories
│   ├── router.py           # Route group consolidation
│   ├── entries/            # Generic entity CRUD kernel (12 routes)
│   ├── features/           # Product features (search, PM calendar, reports…)
│   ├── system/             # Admin & infrastructure endpoints
│   └── schemas/            # Pydantic request/response models
│
├── entities/               # Entity metadata loader
│   └── __init__.py         # load_all_entities(), feature-flag filtering
│
├── meta/                   # Metadata registry
│   ├── registry.py         # FieldMeta, NamingMeta, ActionMeta, TabConfig
│   ├── model_introspection.py # Derives field schema from SQLAlchemy models
│   ├── schema_factory.py   # Builds Pydantic write/read schemas
│   └── schema_cache.py     # Hash-cached generated schemas
│
└── templates/              # Jinja2 email templates
```

---

## Dependency Injection Pattern

All services are wired at the API boundary via `api/dependencies.py`. No service instantiates its own dependencies.

```python
# api/dependencies.py
async def get_entity_service(db: AsyncSession = Depends(get_db)):
    repo = EntityRepository(db)
    rbac = RBACAppService(AuthRepository(db), PermissionCache())
    return EntityService(repo, rbac)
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
python -m app.forge migrate -m "add my_entity"

# 3. Add app/modules/<module>/entities/<entity>.json for UI config
#    (labels, list-view flags, options, rbac — field schema is derived
#    from the model at load time; only columns declared in `fields` are
#    exposed through generic CRUD)
```

Legacy: the entity JSON drives API routing, list and detail views, form fields, workflow, and permissions for the generic layer. New code does not use this pattern. See `docs/DEVIN.md` (Target architecture) and the migration plan.

---

## Forge CLI Reference

Legacy. Use only to maintain the generic entity layer until it is removed. New modules are hand-written (see `docs/DEVIN.md`).

Run from `backend/` with the virtualenv active.

| Command                                    | Description                           |
| ------------------------------------------ | ------------------------------------- |
| `python -m app.forge migrate -m "msg"`     | Generate + apply a migration          |
| `python -m app.forge migrate --status`     | View pending migrations               |
| `python -m app.forge migrate --apply-only` | Apply without generating              |
| `python -m app.forge migrate --rollback N` | Roll back N migrations                |
| `python -m app.forge status`               | System status (modules, entities, DB) |
| `python -m app.forge generate-types`       | TypeScript interfaces from entities   |

---

## Layer READMEs

Each layer has its own README with conventions, rules, and examples:

| Layer          | README                                               |
| -------------- | ---------------------------------------------------- |
| Domain         | [domain/README.md](domain/README.md)                 |
| Core           | [core/README.md](core/README.md)                     |
| Infrastructure | [infrastructure/README.md](infrastructure/README.md) |
| Application    | [application/README.md](application/README.md)       |
| Modules        | [modules/README.md](modules/README.md)               |
| API            | [api/README.md](api/README.md)                       |

---

## Key Rules (Quick Reference)

| Rule                                  | Detail                                                                                                               |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| **No infrastructure in application**  | Application services receive repos/services via constructor injection, never import them directly                    |
| **No application in infrastructure**  | Infrastructure adapters (email factory, print assemblers) may consume application formatters/resolvers, not services |
| **Domain has zero imports**           | `domain/` contains only `typing`, `dataclasses`, `abc`                                                               |
| **All DB access via repositories**    | Never write SQLAlchemy queries outside `infrastructure/database/repositories/`                                       |
| **All DI wired in `dependencies.py`** | Routes never instantiate services; always use `Depends()`                                                            |
| **Hooks over if/elif**                | Business logic on save/workflow must use the hook registry                                                           |
| **One source of truth for utilities** | Shared doc helpers live in `application/utils/doc_utils.py` only                                                     |
