"""
Master API Router - Consolidated API Layer
========================================
Central hub connecting all routes in the consolidated API structure.

Route groups:
  SYSTEM  (/api/*)           — infrastructure: auth, meta, workflow, admin,
                               profile, setup, health, version, feature-flags,
                               audit-log
  SERVICE (/api/*)           — shared utilities: notifications, email
  FEATURE (/api/features/*)  — product features: diagram, pm-calendar, search, comments,
                               favorites, tags, timeline, notifications
  APP     (/api/*)           — cross-domain features: dashboard, reports, stock-count, branding
  TEST    (/api/test/*)      — dev-only scheduler triggers
"""
from importlib import import_module
from collections.abc import Sequence
from enum import Enum
from typing import cast

from fastapi import APIRouter, Depends
from fastapi.routing import APIRoute

from app.api.public_routes import PUBLIC_ROUTES, SELF_AUTHENTICATED_ROUTES
from app.core.security import require_authenticated_user

# Create master router
api_router = APIRouter()

def _include_route_modules(
    module_paths: Sequence[str],
    *,
    prefix: str | None = None,
    tags: Sequence[str | Enum],
    dependencies: Sequence[Depends] = (),
) -> None:
    for module_path in module_paths:
        router = import_module(module_path).router
        api_router.include_router(
            router, prefix=prefix or "", tags=cast(list[str | Enum], list(tags)), dependencies=list(dependencies)
        )



# Infrastructure concerns — routes served at their own prefixes under /api/
SYSTEM_ROUTE_MODULES = [
    "app.api.system.meta",
    "app.api.system.auth",
    "app.api.system.registration",
    "app.api.system.workflow",
    "app.api.system.admin",
    "app.api.system.profile",
    "app.api.system.setup",
    "app.api.system.users",
    # New system endpoints
    "app.api.system.health",
    "app.api.system.version",
    "app.api.system.feature_flags",
    "app.api.system.audit_log",
]

# Shared service utilities — kept for backward compat (shims to features/)
SERVICE_ROUTE_MODULES = [
    "app.api.services.email",
]

# Platform-level app routes — cross-domain, no /features prefix
APP_ROUTE_MODULES = [
    "app.api.system.branding_settings",
    "app.api.features.reports",
    "app.api.app.audit_ledger",
    "app.api.app.project_tasks",
    "app.api.app.workspaces",
    "app.api.app.departments",
    "app.api.app.planner",
    "app.api.app.payroll",
    "app.api.app.attendance",
    "app.api.app.utils",
    "app.api.app.bahandi_integration",
    "app.api.app.inventory",
    "app.api.features.notifications.inbox",
]

# Product features — routes served under /api/features/
FEATURE_ROUTE_MODULES = [
    "app.api.features.assistant",
    "app.api.features.search",
    "app.api.features.comments",
    "app.api.features.tags",
    "app.api.features.user_activity",
    "app.api.features.user_settings",
]

_include_route_modules(SYSTEM_ROUTE_MODULES, tags=["System"])
# SERVICE modules are NOW shims; they re-export from features/ — included without prefix
_include_route_modules(SERVICE_ROUTE_MODULES, tags=["Services"])
_include_route_modules(APP_ROUTE_MODULES, tags=["App"])
_include_route_modules(FEATURE_ROUTE_MODULES, prefix="/features", tags=["Features"])


def _require_authentication_by_default(router: APIRouter) -> None:
    exempt = PUBLIC_ROUTES | SELF_AUTHENTICATED_ROUTES
    for route in router.routes:
        if not isinstance(route, APIRoute):
            continue
        if all((method, f"/api{route.path}") in exempt for method in route.methods):
            continue
        route.dependencies.append(Depends(require_authenticated_user))


_require_authentication_by_default(api_router)

# ---------------------------------------------------------------------------
# Module labels used by the custom OpenAPI post-processor in main.py
# ---------------------------------------------------------------------------

MODULE_LABELS: dict[str, dict[str, str]] = {
    "core": {
        "label": "Core Framework",
        "description": "Users, roles, permissions, workflows, audit logs, and system configuration.",
    },
    "project_tasks": {
        "label": "Project & Task Management",
        "description": "Projects, task types, tasks, and user assignments.",
    },
    "collaboration_audit": {
        "label": "Collaboration & Audit",
        "description": "In-app notifications, audit trail, and ledger entries.",
    },
    "utils": {
        "label": "Utils",
        "description": "Link shortener and QR generator.",
    },
    "inventory": {
        "label": "Inventory & Purchasing",
        "description": "Shared inventory, purchase requests, and receipt confirmation.",
    },
}

__all__ = ["api_router", "MODULE_LABELS"]
