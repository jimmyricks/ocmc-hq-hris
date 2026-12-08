<!-- SCOPE: Core Framework Module Developer Guide - Public API documentation for module developers -->

# Core Framework Module Developer Guide

Quick Navigation: [Overview](#overview) | [Importing Entities](#importing-core-entities) | [Using Schemas](#using-schemas) | [API Reference](#api-reference) | [Best Practices](#best-practices)

---

## Overview

The Core Framework provides foundational entities that are automatically available to all modules: authentication and authorization, infrastructure logging, display ordering, user settings, and the workflow engine.

### Available Core Entities

| Category           | Entities                                                                  | Purpose                              |
| ------------------ | ------------------------------------------------------------------------- | ------------------------------------ |
| **Auth**           | User, Role, EntityPermission, UserSession, APIKey                         | Authentication & authorization       |
| **Infrastructure** | ErrorLog, AuditLog, EmailLog, NotificationSubscription, ScheduledJobLog,  | System logging, notifications, jobs  |
|                    | WorkflowLedger, Comment, Tag, RecordTag, DiagramLayout, UserActivity      |                                      |
| **Ordering**       | ModuleOrder, EntityOrder                                                  | Module/entity display order          |
| **Settings**       | UserSettings                                                              | Per-user settings                    |
| **Series**         | Series                                                                    | Auto-increment ID series             |
| **Workflow**       | WorkflowState, WorkflowAction, Workflow, WorkflowStateLink,               | State machine & workflow engine      |
|                    | WorkflowTransition                                                        |                                      |

### Key Features

- **Auto-Availability**: Entities available immediately on import
- **No Side Effects**: Importing does not trigger database operations
- **Stable API**: Public API guaranteed stable across versions

---

## Importing Core Entities

```python
from app.core.framework import User, Role
from app.core.framework import AuditLog, ErrorLog

# Use directly
user = User(username='john', email='john@example.com', ...)
```

The full public API is the `__all__` list in `app/core/framework/__init__.py`.

---

## Using Schemas

Pydantic schemas are available for validation:

```python
from app.core.framework.schemas import UserCreate, UserUpdate
from app.core.framework.schemas import AuditLogCreate

# Validate user creation data
user_data = UserCreate(
    username='john',
    email='john@example.com',
    full_name='John Doe',
    password='secure_password'
)
```

---

## API Reference

### Exported Models

```python
from app.core.framework import (
    # Auth Entities
    User,                    # User model (table: core_users)
    Role,                    # Role model (table: core_roles)
    EntityPermission,        # Permission model (table: core_entity_permissions)
    user_roles,              # Association table

    # Infrastructure Entities
    ErrorLog,                # Error logging (table: core_error_log)
    AuditLog,                # Audit trail (table: core_audit_log)
    EmailLog,                # Email logging (table: core_email_log)
    NotificationSubscription, # User notification subscriptions (table: core_notification_subscription)
    ScheduledJobLog,         # Scheduled job execution logs (table: core_scheduled_job_log)
    WorkflowLedger,          # Workflow ledger entries (table: core_workflow_ledger)
    UserActivity,            # User activity feed (table: core_user_activity)

    # Ordering Entities
    ModuleOrder,             # Module display order (table: core_module_orders)
    EntityOrder,             # Entity display order (table: core_entity_orders)

    # Workflow Entities
    WorkflowState,           # Global workflow state (table: core_workflow_states)
    WorkflowAction,          # Global workflow action (table: core_workflow_actions)
    Workflow,                # Per-entity workflow config (table: core_workflows)
    WorkflowStateLink,       # State-workflow junction (table: core_workflow_state_links)
    WorkflowTransition,      # State transitions (table: core_workflow_transitions)
    generate_slug,           # Utility: convert label to slug
)
```

### Schema Exports

```python
from app.core.framework.schemas import (
    # User Schemas
    UserBase, UserCreate, UserUpdate, UserInDB, User, UserWithRoles,

    # Role Schemas
    RoleBase, RoleCreate, RoleUpdate, RoleInDB, Role,

    # Permission Schemas
    EntityPermissionBase, EntityPermissionCreate, EntityPermissionUpdate,
    EntityPermissionInDB, EntityPermission,

    # Infrastructure Schemas
    ErrorLogBase, ErrorLogCreate, ErrorLogInDB, ErrorLog,
    AuditLogBase, AuditLogCreate, AuditLogInDB, AuditLog,
)
```

---

## Best Practices

| Practice          | Recommendation                                               |
| ----------------- | ------------------------------------------------------------ |
| **Import Method** | Prefer direct imports: `from app.core.framework import User` |
| **Validation**    | Use Pydantic schemas for input validation                    |
| **Extension**     | Extend via modules, never modify core entities               |

### Core Framework Contract

1. **Auto-Availability**: Core entities available immediately on import
2. **No Side Effects**: Importing does not trigger database operations
3. **Stable API**: `app.core.framework` public API is version-stable

### Example: Module Referencing a Core Entity

```python
# modules/my_module/models/my_model.py
from sqlalchemy import Column, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.base_model import BaseModel
from app.core.framework import User  # Import core entity


class MyModel(BaseModel):
    __tablename__ = 'my_model'

    name = Column(String, nullable=False)
    created_by = Column(String, ForeignKey('core_users.id'))  # Reference core table

    # Relationship to core User (optional)
    creator = relationship('User', backref='my_models')
```

---

## Troubleshooting

### Import errors

| ✅ Correct Path                                     | ❌ Incorrect Path                            |
| --------------------------------------------------- | -------------------------------------------- |
| `from app.core.framework import User`               | `from app.core.framework.models import User` |
| `from app.core.framework.schemas import UserCreate` | `from app.models import UserCreate`          |

---

## Maintenance

**Owner:** Backend Architecture Team  
**Review Cycle:** Per major release  
**Last Updated:** 2026-12-08

<!-- Agent Entry: Use this guide when implementing modules that depend on core framework entities. Refer to architecture docs for system-wide patterns. -->
