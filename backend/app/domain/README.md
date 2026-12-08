# Domain Layer

**Clean Architecture Position:** Innermost layer — no external dependencies.

The domain layer defines the _language_ of the system: what can go wrong (exceptions), and what contracts other layers must satisfy (protocols). Nothing here imports from FastAPI, SQLAlchemy, or any other framework.

---

## Contents

```
domain/
├── exceptions.py       # Business exception hierarchy
├── constants/
│   └── field_types.py  # Shared field type constants
└── protocols/          # Typed Protocol interfaces
    ├── auth_repository.py
    ├── branding_store.py
    ├── cache_protocol.py
    ├── document_service.py
    ├── email_service.py
    ├── event_bus.py
    ├── naming_repository.py
    ├── permission_repository.py
    ├── rbac_protocol.py
    ├── serializable.py
    ├── unit_of_work.py
    └── workflow_repository.py
```

---

## Exceptions (`exceptions.py`)

All business errors start here. Infrastructure and application layers raise these; the API layer translates them to HTTP responses.

| Exception                                        | When to raise               |
| ------------------------------------------------ | --------------------------- |
| `DomainException`                                | Base — never raise directly |
| `EntityNotFoundError(entity, identifier)`        | Record does not exist       |
| `DocumentNotFoundError`                          | Document lookup miss        |
| `ValidationError(message, field_errors)`         | Business rule violation     |
| `PermissionDeniedError(message, entity, action)` | RBAC check failed           |
| `DuplicateRecordError(message, details)`         | Unique constraint violated  |
| `WorkflowError(message, current_state, action)`  | Illegal state transition    |
| `WorkflowTransitionError`                        | Workflow transition failure |

```python
# Raising from an application service or module service
from app.domain.exceptions import EntityNotFoundError, WorkflowError

raise EntityNotFoundError("task", record_id)
raise WorkflowError("Cannot approve from Closed", current_state="Closed", action="Approve")
```

The API layer (`core/exceptions.py`) maps these to HTTP status codes automatically.

---

## Protocols (`protocols/`)

Protocols are pure Python `typing.Protocol` interfaces. They describe what a collaborator must be able to do, without coupling to any implementation.

### Why protocols matter

- Application services depend on protocols, not concrete classes → easy to test with mocks
- Infrastructure implementations can be swapped (e.g., Redis cache replaces in-memory TTL cache) without touching application code
- Circular imports become impossible

### Key protocols

#### `WorkflowRepositoryProtocol` — State Machine

```python
class WorkflowRepositoryProtocol(Protocol):
    async def get_workflow(self, entity: str) -> dict | None: ...
    async def get_available_actions(self, entity: str, current_state: str, role: str) -> list[str]: ...
    async def validate_transition(self, entity: str, from_state: str, action: str) -> bool: ...
```

#### `EmailServiceProtocol` — Sending (no SMTP details)

```python
class EmailServiceProtocol(Protocol):
    async def send(self, to: list[str], subject: str, body: str, ...) -> None: ...
```

#### `CacheProtocol` — Pluggable Cache

```python
class CacheProtocol(Protocol):
    def get(self, key: str) -> Any | None: ...
    def set(self, key: str, value: Any, ttl: int | None = None) -> None: ...
    def delete(self, key: str) -> None: ...
```

#### `BrandingStoreProtocol` — Config Storage

```python
class BrandingStoreProtocol(Protocol):
    def load(self) -> dict[str, Any]: ...
    def save(self, data: dict[str, Any]) -> dict[str, Any]: ...
```

---

## Rules for This Layer

| Rule                                            | Reason                                                                   |
| ----------------------------------------------- | ------------------------------------------------------------------------ |
| **No imports from `app.*` except `app.domain`** | Domain must be framework-free                                            |
| **No SQLAlchemy, FastAPI, Pydantic models**     | Pure Python only                                                         |
| **Protocols use `typing.Protocol`, not ABC**    | Structural subtyping — implementations don't need to declare inheritance |
| **Exceptions carry context**                    | Always include entity name, action, or field in the exception            |
| **No business logic**                           | Domain defines contracts, not algorithms                                 |

---

## Adding a New Protocol

When application code needs a new kind of collaborator (e.g., a PDF renderer):

1. Create `domain/protocols/pdf_renderer.py`
2. Define a `typing.Protocol` with only the methods needed
3. Write the infrastructure implementation in `infrastructure/pdf/`
4. Wire it in `api/dependencies.py`

```python
# domain/protocols/pdf_renderer.py
"""
Domain Layer: PDF Renderer Protocol
Clean Architecture Layer: Domain
Responsibility: Interface for PDF generation — no rendering engine details.
"""
from typing import Protocol

class PdfRendererProtocol(Protocol):
    async def render(self, template: str, context: dict) -> bytes: ...
```

---

## Testing

Because protocols are pure Python, application services that depend on them can be tested without a database or SMTP server:

```python
from unittest.mock import AsyncMock

async def test_module_service():
    mock_repo = AsyncMock()
    mock_repo.get_by_id.return_value = {"id": "T-001", "title": "Test"}
    svc = MyService(repo=mock_repo)
    result = await svc.get("T-001")
    assert result["id"] == "T-001"
```
