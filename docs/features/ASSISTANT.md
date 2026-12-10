---
date_created: 2026-11-27
date_modified: 2026-12-10
title: OCMC Workspace Assistant
description: Technical setup, safety boundaries, and current maintenance state of the assistant feature
---

# OCMC Workspace Assistant

> Maintainer reference: this file covers technical setup. For the client-facing
> page, see [Assistant Chat](assistant/GUIDE.md).

## Current state

The authenticated assistant page exists at `/assistant`, and the backend keeps
conversation history, retention, provider usage accounting, and daily message
limits. The project/task tool implementation is **under repair**: it still has
legacy lazy imports from the removed generic entity layer, so tool-backed
project and task operations can fail at runtime. Do not describe those write
operations as reliable until the tools are rewritten against explicit module
services.

## Backend configuration

Set the provider key in the backend environment or secret manager. Other
settings are optional:

```env
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-120b
ASSISTANT_DAILY_MESSAGE_LIMIT=20
ASSISTANT_CONVERSATION_RETENTION_DAYS=7
ASSISTANT_USAGE_RETENTION_DAYS=7
ASSISTANT_MAX_OUTPUT_TOKENS=800
ASSISTANT_PROVIDER_REQUESTS_PER_MINUTE=20
ASSISTANT_PROVIDER_TOKENS_PER_MINUTE=6000
```

The provider key is read only by the backend and is never sent to the browser.
`GET /api/features/assistant/status` reports whether it is configured.

## Data and limits

- Conversations are stored per user with workspace context, messages, and
  provider usage counters.
- A new user message renews the conversation's seven-day inactivity expiry.
- Expired conversations, messages, and pending confirmations are removed by
  cleanup jobs.
- Each user has a daily message limit, including confirmation replies.
- Provider rate limits use response headers plus conservative local guards and
  return `429` with `Retry-After` when exhausted.

## Required tool boundaries

When the assistant is repaired or extended:

1. Derive identity, roles, and workspace from the authenticated request, never
   from chat text.
2. Use an explicit tool allowlist; never accept arbitrary entity names, URLs,
   SQL, or database operations from the model.
3. Call explicit module services or typed route handlers so RBAC, row scope,
   validation, workflow, audit, and notification behavior remain intact.
4. Bind destructive confirmations to the authenticated user and conversation,
   expire them quickly, and consume them atomically.
5. Re-check authorization when a confirmed write executes.
6. Keep HR/payroll calculations and unrestricted workspace search outside the
   assistant unless separately designed and reviewed.
