# Application Layer Documentation

## Architecture Decision Records

| ADR                                             | Title                            | Description                                                          |
| ----------------------------------------------- | -------------------------------- | -------------------------------------------------------------------- |
| [ADR-001](adr-001-core-framework-separation.md) | Core Framework Entity Separation | Rationale for consolidating core entities into `app/core/framework/` |

## Features

| Feature                           | Description                                                                            | File                                                                 |
| --------------------------------- | -------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| **RBAC Service**                  | Role-based access control with `effective_permissions()`                               | [rbac-service.md](rbac-service.md)                                   |
| **Workflow Service**              | Workflow state management and transition orchestration                                 | [workflow-service.md](workflow-service.md)                           |
| **Workflow Progress Service**     | Hierarchical workflow progress trees                                                   | [workflow-progress-service.md](workflow-progress-service.md)         |
| **Hooks System**                  | Decorator-based lifecycle hook registry                                                | [hooks-system.md](hooks-system.md)                                   |
| **Branding Service**              | Organization branding configuration and logo management                                | [branding-service.md](branding-service.md)                           |
| **Email Notifications**           | Subscription-based email alerts for record and workflow events                         | [email-notifications.md](email-notifications.md)                     |

## Architecture Overview

The Application layer orchestrates domain operations and coordinates between the Domain and Infrastructure layers. Each feature documented here represents a cohesive business capability with defined APIs, data models, and integration points. Most module-specific business logic lives in `app/modules/<module>/services.py`; the services here are cross-module or framework-level.

## Documentation Standards

Each feature document MUST include:

- Domain model with field definitions
- API endpoint specifications
- Frontend component mappings
- Integration points and triggers
- State management patterns
- Testing approach

## Quick Reference

### Common Patterns

- **Data Tables**: UTable + TanStack Table with custom cell templates
- **Loading States**: Skeleton rows with carousel animation
- **State Management**: Pinia stores with computed properties
- **API Integration**: REST endpoints with async/await patterns
- **Error Handling**: Toast notifications with color-coded severity

### File Locations

- **Backend APIs**: `backend/app/api/`
- **Application Services**: `backend/app/application/services/`
- **Core Framework**: `backend/app/core/framework/` — Auth, Workflow, infrastructure entities
- **Frontend Pages**: `frontend/src/routes/`
- **Domain Logic**: `backend/app/domain/`
- **Infrastructure**: `backend/app/infrastructure/`

### Core Framework Quick Reference

| Import Path                                                                  | Entities Available      |
| ---------------------------------------------------------------------------- | ----------------------- |
| `from app.core.framework import User, Role`                                  | Authentication entities |
| `from app.core.framework import WorkflowState, Workflow`                     | Workflow engine         |
| `from app.core.framework import ErrorLog, AuditLog, EmailLog`                | Infrastructure logging  |
| `from app.core.framework import ModuleOrder, EntityOrder`                    | Display ordering        |

See [MODULE_DEVELOPER_GUIDE.md](../../core/framework/MODULE_DEVELOPER_GUIDE.md) for complete API reference.
