---
date_created: 2026-07-14
date_modified: 2026-12-10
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
├── design/
├── erd/
├── features/
├── hris/
├── sprints/
└── user-journeys/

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

### Architecture

The backend is explicit code end to end: SQLAlchemy models, Pydantic v2
schemas, one router per module, and a typed frontend client per module. The
generic entity layer (metadata registry, entity JSON, `/api/entity` routes)
was removed in the 2026-12 migration.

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
- Reintroducing a metadata-driven or generic entity layer. Behavior is
  explicit: models, schemas, routers, and services per module.
- Storing tokens or secrets in browser storage, or returning password hashes in any response.

## Security

- Follow `AGENTS.md` and `docs/auth/README.md` for authentication, sessions,
  roles, and route protection.
- Every new route is protected by default. Public or self-authenticated routes
  must be listed in `app/api/public_routes.py`.
- Never log credentials, tokens, or personal data beyond routing metadata.

## Maintenance

- Add new documents to `docs/INDEX.md`.
- Update `date_modified` on every change.
- Archive or delete obsolete documents rather than leaving stale copies.
