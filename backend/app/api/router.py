"""
Master API Router - Consolidated API Layer
========================================
Central hub connecting all routes in the consolidated API structure.

Route groups:
  ENTRY   (/api/entity/*)    — generic entity CRUD kernel
  SYSTEM  (/api/*)           — infrastructure: auth, meta, workflow, import-export, admin,
                               profile, setup, health, version, attachments, feature-flags,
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

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.routing import APIRoute

from app.api.public_routes import PUBLIC_ROUTES, SELF_AUTHENTICATED_ROUTES
from app.core.permissions import EXPLICIT_ENTITIES
from app.core.security import require_authenticated_user

# Create master router
api_router = APIRouter()

# Register per-entity business APIs before entry routes are mounted
import app.modules.collaboration_audit.entities  # noqa: E402, F401
import app.modules.project_tasks.entities  # noqa: E402, F401
import app.modules.utils.entities  # noqa: E402, F401


def _refuse_explicit_entities(request: Request) -> None:
    """Generic entity routes do not serve entities that have explicit module routes."""
    if request.path_params.get("entity") in EXPLICIT_ENTITIES:
        raise HTTPException(status_code=404, detail="Not found")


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


# Generic entity CRUD kernel — all routes served under /api/entity/
ENTRY_ROUTE_MODULES = [
    "app.api.entries.entity_crud",
    "app.api.entries.entity_list",
    "app.api.entries.entity_workflow",
    "app.api.entries.entity_actions",
    "app.api.entries.entity_audit",
    "app.api.entries.entity_print",
    "app.api.entries.entity_options",
    "app.api.entries.entity_prefill",
    "app.api.entries.entity_children",
    "app.api.entries.entity_attachments",
    "app.api.entries.entity_tree",
    "app.api.entries.entity_fetch_from",
]

# Infrastructure concerns — routes served at their own prefixes under /api/
SYSTEM_ROUTE_MODULES = [
    "app.api.system.meta",
    "app.api.system.auth",
    "app.api.system.workflow",
    "app.api.system.import_export",
    "app.api.system.admin",
    "app.api.system.profile",
    "app.api.system.setup",
    "app.api.system.users",
    # New system endpoints
    "app.api.system.health",
    "app.api.system.version",
    "app.api.system.attachments",
    "app.api.system.feature_flags",
    "app.api.system.audit_log",
]

# Shared service utilities — kept for backward compat (shims to features/)
SERVICE_ROUTE_MODULES = [
    "app.api.services.notifications",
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
]

# Product features — routes served under /api/features/
FEATURE_ROUTE_MODULES = [
    "app.api.features.assistant",
    "app.api.features.search",
    "app.api.features.comments",
    "app.api.features.favorites",
    "app.api.features.tags",
    "app.api.features.timeline",
    "app.api.features.user_activity",
    "app.api.features.user_settings",
    # notifications served at /api/notifications via SERVICE_ROUTE_MODULES for backward compat
]

_include_route_modules(ENTRY_ROUTE_MODULES, prefix="/entity", tags=["Entities"], dependencies=[Depends(_refuse_explicit_entities)])
_include_route_modules(SYSTEM_ROUTE_MODULES, tags=["System"])
# SERVICE modules are NOW shims; they re-export from features/ — included without prefix
# to preserve existing /api/notifications/... URLs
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
