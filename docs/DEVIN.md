---
date_created: 2026-07-14
date_modified: 2026-12-07
title: AI Documentation Style Guide
description: Documentation and architecture rules for AI agents working on the OC HQ project
---

# AI Documentation Style Guide

This guide ensures all project documentation and code are consistent, discoverable, and maintainable.

## Required Frontmatter

Every markdown file must start with:

```yaml
---
date_created: YYYY-MM-DD
date_modified: YYYY-MM-DD
title: Short Title
description: Optional one-line summary
---
```

Update `date_modified` every time a file is edited.

## File Organization

- Keep the `docs/` directory clean by placing related documents in subdirectories.
- Use `docs/INDEX.md` as the single table of contents.
- Use `epics/` for product-level feature epics and backlog items.
- Do not duplicate content; link to the source document instead.

## Directory Layout

```
docs/
├── INDEX.md
├── DEVIN.md
├── architecture/
├── auth/
├── erd/
├── hris/
└── migration/

AGENTS.md             <- project rules for AI agents (repository root)
epics/
```

## Writing Rules

1. **Use Markdown** with clear headings.
2. **Be concise**; avoid unnecessary explanations.
3. **Use Mermaid** for ERD, architecture, and workflow diagrams.
4. **Define data models** in tables with field, type, and description columns.
5. **Include audit and ledger** considerations for any model that tracks state or money.
6. **No emojis** unless explicitly requested.
7. **No redundant copies** of the same information.

## Code Architecture Standards

### Target architecture

The backend is migrating from a metadata-driven generic layer to explicit code.
Write new code to this target, even where legacy code still exists. The
migration plan and tracker are in `docs/migration/` and the plan file.

- **Core** (`app/core/`): framework code only. Configuration, database session,
  security, role codes, and the permission map. No domain rules.
- **Modules** (`app/modules/<module>/`): domain behavior. Each module owns its
  SQLAlchemy models (`models/`), Pydantic v2 request and response schemas
  (`schemas.py`), services (`services.py`), and its router.
- **API** (`app/api/`): thin routers. A handler parses input, calls a service,
  and returns a schema. Routers are mounted in `app/api/router.py`.
- **Infrastructure** (`app/infrastructure/`): repositories and adapters for
  persistence, email, and storage. Domain code depends on abstractions.
- Business rules live in services. Permission and row-scope checks run in
  services or in a shared dependency, never only in the frontend.
- The frontend calls explicit endpoints. Field lists come from response schemas.

### Legacy (remove in Phase 3)

These exist today and must not grow:

- Entity JSON files under `modules/*/entities/`.
- `MetaRegistry`, the metadata registry and `schema_cache`.
- The generic `/api/entity/...` routes and `api/entries/`.
- `backend/app/forge.py`, which generates metadata and models.

Do not add new behavior that depends on them. When you change a legacy module,
move the part you touch to the target pattern if the migration plan calls for it.

### DRY + SOLID

- **DRY** — do not duplicate validation rules, metadata, constants, or business logic.
- **Single Responsibility** — one class or file per entity behavior.
- **Open/Closed** — extend behavior through composition, not by editing stable core code.
- **Liskov Substitution** — derived classes must be usable wherever the base is expected.
- **Interface Segregation** — keep small, focused interfaces for repositories and services.
- **Dependency Inversion** — depend on abstractions (interfaces, protocols) rather than concrete implementations.

### Anti-Patterns to Avoid

- Hardcoding business logic in views, controllers, or route handlers.
- Duplicating validation, permissions, or state-machine rules across the stack.
- Magic strings, hard-coded IDs, or ad-hoc conditionals for entity behavior. Use
  shared constants such as role codes.
- Monolithic files that mix multiple entities or concerns.
- Direct database access from UI or API layers.
- Skipping `AuditLog` or `Ledger` for state or financial changes.
- Mixing framework code with domain logic.
- Relying on entity JSON or metadata to define behavior in new code.
- Storing tokens or secrets in browser storage, or returning password hashes in any response.

## Security

- Follow `AGENTS.md` and `docs/auth/README.md` for authentication, sessions,
  roles, and route protection.
- Every new route is protected by default. Public or self-authenticated routes
  must be listed in `app/api/public_routes.py`.
- Never log credentials, tokens, or personal data beyond routing metadata.

## Legacy tooling: forge.py

- `backend/app/forge.py` generates metadata files and models for the legacy layer.
- Do not use it for new modules. Hand-write models, schemas, and migrations for
  new code.
- It is removed with the generic layer in Phase 3 of the migration.

## Maintenance

- Add new documents to `docs/INDEX.md`.
- Update `date_modified` on every change.
- Archive or delete obsolete documents rather than leaving stale copies.
