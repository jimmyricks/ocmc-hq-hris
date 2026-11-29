---
title: OCMC Workspace Assistant
---

# OCMC Workspace Assistant

> Maintainer reference: this file covers technical setup. For what signed-in
> clients can currently do, see [Assistant Chat](assistant/GUIDE.md).

## Current Setup

- The authenticated AI Chatbot page lives at `/assistant` and is linked in the sidebar below Tools.
- `POST /api/features/assistant/chat` uses GROQ tool calling with server-side conversation history.
- The assistant covers project and task reads, the user's assigned tasks, assignment lookup, pending submission reviews, CRUD, task assignment, task submission, submission review, task-type lookup, and scoped project-member lookup.
- Reads use the existing authenticated API handlers. Before a change, the assistant asks for missing details that matter (project manager, task assignee, priority, due date) and proceeds with defaults when the user does not specify them. Create, update, assign, submit, and review writes execute immediately through the existing APIs; only project/task deletes still return a proposal that waits for a separate `yes`.
- Conversations are stored per user with their workspace context, messages, and provider usage counters. Each new user message renews a seven-day inactivity expiry; an hourly job and opportunistic cleanup delete expired conversations, their messages, and pending confirmations.
- `GET /api/features/assistant/conversations` lists the signed-in user's non-expired conversations across workspaces. `GET /api/features/assistant/conversations/{id}` returns one transcript. `GET /api/features/assistant/usage` returns the current daily quota.
- Each user can send `ASSISTANT_DAILY_MESSAGE_LIMIT` chat messages per day (default 20), including confirmation replies. Groq organization RPM/TPM limits are handled with provider headers, usage accounting, a conservative process-local request/token guard, and `429` responses with `Retry-After`.

## Backend Configuration

Set the key in the backend environment or a secret manager. The model setting is optional:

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

The provider key is only read by the backend and is never sent to the browser. `GET /api/features/assistant/status` reports whether the key is configured.

## Agent Boundaries

1. Derive user identity and roles from the authenticated request, never from chat text.
2. Expose only the project/task tool allowlist; do not accept arbitrary entity names, URLs, or database operations from the model.
3. Use existing project/task endpoints so RBAC, row scope, and active workspace rules are preserved.
4. Bind proposals to the authenticated user and conversation, expire them after five minutes, and consume them atomically before execution.
5. Re-check authorization when a user confirms a write. Task status transitions remain on existing workflow paths.

Available operations include `list_projects`, `get_project`, `create_project`, `update_project`, `delete_project`, `list_tasks`, `get_task`, `create_task`, `update_task`, `delete_task`, `find_project_members`, `find_users`, `find_task_types`, `list_my_tasks`, `list_task_assignments`, `list_pending_reviews`, `assign_task`, `submit_task`, and `review_submission`.

HR/payroll calculations and unrestricted workspace/entity search are not part of this release. Submission and approval requests route through the existing task workflow services so assignment, review, audit, notification, and payroll side effects are preserved.
