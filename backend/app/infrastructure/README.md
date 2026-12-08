# Infrastructure Layer

**Clean Architecture Position:** Layer 3 — External adapters and framework wiring.

The infrastructure layer is where the application touches the outside world: databases, email servers, file systems, caches, schedulers, and third-party libraries. Every class here implements a domain protocol or provides a technical capability consumed by the application layer.

**Import rule:** Infrastructure may import from `domain/` and `core/`. It must **never** be imported by `application/` directly — only wired via `api/dependencies.py`.

---

## Contents

```
infrastructure/
├── cache/
│   ├── ttl_cache.py            # In-memory TTL cache
│   └── permission_cache.py     # Role-permission cache with TTL
├── database/
│   ├── connection.py           # Re-exports engine, session, Base from core
│   ├── unit_of_work.py         # SQLAlchemyUnitOfWork (async transaction scope)
│   ├── coercion.py             # Value coercion for raw payloads
│   ├── query/                  # Filter clause / query builders
│   │   ├── filter_builder.py
│   │   └── filter_clause_builder.py
│   └── repositories/
│       ├── auth_repository.py                # User, Role, Permission queries
│       ├── workflow_repository.py            # Workflow state machine queries
│       ├── naming_repository.py              # Auto-increment series (WO-001, PR-002…)
│       ├── dashboard_repository.py           # Aggregation / raw SQL metrics
│       ├── dashboard_base.py
│       ├── notification_subscription_repository.py  # Notification preferences
│       ├── user_activity_repository.py
│       └── user_settings_repository.py
├── email/
│   ├── smtp_service.py         # Async SMTP via aiosmtplib (implements EmailServiceProtocol)
│   ├── template_renderer.py    # Jinja2 template rendering (implements EmailTemplateRendererProtocol)
│   └── notification_factory.py # Builds EmailNotificationDispatcher with all wiring
├── events/
│   └── domain_event_bus.py     # In-process pub/sub
├── logging/
│   ├── email_logger.py         # Logs email send attempts to email_log table
│   └── job_logger.py           # Logs scheduled job runs to scheduled_job_log table
├── rate_limit.py               # slowapi Limiter singleton
├── realtime/                   # (directory kept for future Socket.IO infrastructure)
├── scheduler/
│   └── scheduler_adapter.py    # APScheduler async wrapper (SchedulerAdapter)
├── settings/
│   └── branding_store.py       # JSON file-based branding (implements BrandingStoreProtocol)
└── storage/
    ├── __init__.py             # get_storage() factory (local or S3 based on env var)
    ├── base.py                 # StorageBackend Protocol, StoredFile dataclass
    ├── local_storage.py        # LocalStorageBackend
    └── s3_storage.py           # S3StorageBackend (AWS S3 with presigned URLs)
```

---

## Repositories

All database access must go through a repository. Repositories implement domain protocols, so application services depend on the protocol, not the SQLAlchemy class.

There is no generic entity repository: each repository serves one explicit model or concern.

### Auth Repository

User, Role, and Permission queries with eager loading.

```python
from app.infrastructure.database.repositories.auth_repository import AuthRepository

repo = AuthRepository(db)
user = await repo.get_user_by_email("john@example.com")
roles = await repo.get_all_roles()
```

### Workflow Repository

State machine queries for the workflow engine.

```python
from app.infrastructure.database.repositories.workflow_repository import WorkflowRepository

repo = WorkflowRepository(db)
actions = await repo.get_available_actions(...)
```

---

## Email

Email is built in three layers:

| File                      | Role                                           |
| ------------------------- | ---------------------------------------------- |
| `smtp_service.py`         | Sends the email — knows about SMTP only        |
| `template_renderer.py`    | Renders Jinja2 HTML templates                  |
| `notification_factory.py` | Wires these into `EmailNotificationDispatcher` |

The factory is called from `api/dependencies.py` (request context) and from hooks/schedulers (non-request context) using a fresh DB session.

```python
# Non-request context (hooks, schedulers)
from app.infrastructure.email.notification_factory import build_email_notification_dispatcher

async with async_session_maker() as db:
    dispatcher = build_email_notification_dispatcher(db)
    await dispatcher.notify("<catalog_id>", record={...})
```

---

## Schema changes

Entity schema is owned by the SQLAlchemy models in `app/modules/*/models/` and
`app/core/framework/models/`, migrated with Alembic:

```bash
cd backend
DATABASE_URL=postgresql+asyncpg://localhost:5432/<db> .venv/bin/alembic revision --autogenerate -m "add my_entity"
DATABASE_URL=postgresql+asyncpg://localhost:5432/<db> .venv/bin/alembic upgrade head
```

---

## Storage

File storage is pluggable. `get_storage()` returns the correct backend based on `STORAGE_BACKEND` env var.

```python
from app.infrastructure.storage import get_storage

storage = get_storage()
stored = await storage.save(content=file_bytes, filename="photo.jpg", entity="asset", record_id="A-001")
url = stored.url
```

Switch to S3 by setting `STORAGE_BACKEND=s3` with the appropriate AWS env vars.

---

## Cache

`cache/` provides `TTLCache` (in-memory, TTL-based) and `PermissionCache`
(role-permission cache). Both expose module-level singletons (`query_cache`,
`meta_cache`, `permission_cache`); none are wired into request paths today.

---

## Rules for This Layer

| Rule                                      | Detail                                                                                                |
| ----------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| **Implement domain protocols**            | Each repository/service should implement the corresponding `domain/protocols/` Protocol               |
| **No business logic in repositories**     | Repos query data; they do not make decisions about it                                                 |
| **No cross-repository calls**             | Repositories must not call each other                                                                 |
| **Factories live here**                   | DI wiring for infrastructure belongs in this layer (e.g., `notification_factory.py`)                  |
| **No direct imports from `application/`** | Infrastructure must not import application services                                                   |
| **Singletons are module-level**           | Cache and event bus singletons are fine at module level; do not use global state for stateful objects |
