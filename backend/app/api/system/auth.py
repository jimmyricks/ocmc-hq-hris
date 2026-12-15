"""
Authentication routes for login/logout.
"""
from datetime import datetime, timedelta
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status, Header, Response, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.application.services.avatar_service import avatar_url_for
from app.core.config import settings
from app.core.framework.models.auth import User
from app.core.exceptions import APIException
from app.core.security import (
    CurrentUser,
    build_current_user,
    hash_password,
    is_system_admin_user,
    open_session,
    require_authenticated_user,
    revoke_session_by_token,
    rotate_session,
    verify_password,
)
from app.infrastructure.rate_limit import limiter
from app.modules.workspaces.services import WorkspaceService
from app.api.system.meta import (
    MODULE_ICONS,
    MODULE_LABELS,
    _module_order_key,
    get_meta_list_for_user,
)
from app.core.constants.permissions import PERMISSION_FLAGS, ROW_SCOPE_ALL
from app.application.services.access_control.rbac_service import load_effective_permissions
from app.core.permissions import ROLE_ACCESS
from app.infrastructure.database.repositories.auth_repository import AuthRepository
from app.core.roles import RoleCode

router = APIRouter(prefix="/auth", tags=["auth"])


async def get_user_by_login(db: AsyncSession, identifier: str) -> User | None:
    """Get user from core_users table by username or email."""
    result = await db.execute(
        select(User)
        .where(or_(User.username == identifier, func.lower(User.email) == identifier.lower()))
        .options(selectinload(User.roles))
    )
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    """Get an active user with roles for authenticated bootstrap."""
    result = await db.execute(
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.roles))
    )
    return result.scalar_one_or_none()


DEFAULT_MODULE_ICON = "i-lucide-folder"
DEFAULT_ENTITY_ICON = "i-lucide-file-text"
ICON_ALIASES = {
    "tool": "wrench",
    "file-invoice": "file-text",
    "palm-tree": "tree-palm",
}


def _format_label(value: str) -> str:
    return value.replace("_", " ").strip().title()


def _normalize_icon_name(icon: str | None) -> str | None:
    if not icon:
        return None

    normalized = ICON_ALIASES.get(icon, icon).strip()
    if not normalized:
        return None
    if normalized.startswith("i-lucide-"):
        return normalized
    if normalized.startswith("lucide:"):
        return f'i-{normalized.replace(":", "-")}'
    return f"i-lucide-{normalized}"


def _entity_nav_item(entity: dict, fallback_icon: str) -> dict:
    return {
        "label": entity["label"],
        "icon": _normalize_icon_name(entity.get("icon")) or fallback_icon or DEFAULT_ENTITY_ICON,
        "to": f'/{entity["name"]}',
        "entity": entity["name"],
    }


def _group_sort_key(group_label: str, group_entities: list[dict]) -> tuple[int, str]:
    first_entity_order = min(
        (
            entity.get("_sidebar_order", idx)
            for idx, entity in enumerate(group_entities)
        ),
        default=999,
    )
    return (first_entity_order, group_label.lower())


def _build_sidebar_navigation(sidebar_entities: list[dict]) -> list[dict]:
    modules: dict[str, dict] = {}
    module_sequence: list[str] = []

    for idx, raw_entity in enumerate(sidebar_entities):
        entity = {**raw_entity, "_sidebar_order": idx}
        module_key = (entity.get("module") or "other").strip() or "other"
        if module_key not in modules:
            modules[module_key] = {
                "key": module_key,
                "groups": {},
                "ungrouped": [],
            }
            module_sequence.append(module_key)
        module = modules[module_key]

        group_label = (entity.get("group") or "").strip()
        if group_label:
            module["groups"].setdefault(group_label, []).append(entity)
        else:
            module["ungrouped"].append(entity)

    navigation: list[dict] = []

    for module_key in module_sequence:
        module = modules[module_key]
        module_order_key = _module_order_key(module_key)
        module_label = MODULE_LABELS.get(module_order_key, _format_label(module_key))
        module_icon = _normalize_icon_name(MODULE_ICONS.get(module_order_key)) or DEFAULT_MODULE_ICON
        items: list[dict] = []

        for entity in module["ungrouped"]:
            items.append({
                "type": "entity",
                **_entity_nav_item(entity, module_icon),
            })

        grouped_labels = sorted(
            module["groups"],
            key=lambda group_label: _group_sort_key(group_label, module["groups"][group_label]),
        )
        for group_label in grouped_labels:
            group_entities = module["groups"][group_label]
            children = [_entity_nav_item(entity, module_icon) for entity in group_entities]
            if not children:
                continue
            items.append({
                "type": "group",
                "label": group_label,
                "icon": module_icon,
                "children": children,
                "defaultOpen": True,
            })

        if items:
            navigation.append({
                "key": module["key"].replace(" ", "_").lower(),
                "label": module_label,
                "icon": module_icon,
                "items": items,
            })

    return navigation


def _user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "nickname": user.nickname,
        "contact_number": user.contact_number,
        "avatar_url": avatar_url_for(user.avatar_path),
        "is_superuser": user.is_superuser,
        "roles": [r.code for r in user.roles],
    }


async def _permission_map_for_user(
    db: AsyncSession,
    current_user: CurrentUser,
) -> dict[str, dict]:
    """Return every entity permission needed by the authenticated shell."""
    if is_system_admin_user(current_user):
        return {
            entity_name: {
                **{flag: True for flag in PERMISSION_FLAGS},
                "in_sidebar": access.in_sidebar,
                "row_scope": [ROW_SCOPE_ALL],
            }
            for entity_name, access in ROLE_ACCESS[RoleCode.ADMINISTRATOR].items()
        }

    return await load_effective_permissions(
        AuthRepository(db), current_user.roles, current_user.role_ids, current_user.is_superuser
    )


async def _build_boot_payload(
    db: AsyncSession,
    user: User,
    requested_workspace_id: str | None = None,
) -> dict:
    """Assemble the permission-scoped shell bootstrap for a user."""
    current_user = build_current_user(user)

    meta_response = await get_meta_list_for_user(db, current_user)
    meta_list = meta_response.get("data", [])
    sidebar_entities = [m for m in meta_list if m.get("in_sidebar", False)]
    navigation = _build_sidebar_navigation(sidebar_entities)
    permissions = await _permission_map_for_user(db, current_user)

    from app.application.services.dashboards.config import DASHBOARD_DEFINITIONS, DashboardConfigProvider
    from app.infrastructure.database.repositories.dashboard_repository import DashboardRepository
    from app.application.services.dashboards.orchestrator import DashboardOrchestrator

    dashboard_repo = DashboardRepository(db)
    dashboard_service = DashboardOrchestrator(dashboard_repo, current_user)
    widget_configs = dashboard_service.resolve_user_widgets()
    widget_types = [cfg["type"] for cfg in widget_configs]
    allowed_keys = DashboardConfigProvider.resolve_allowed_dashboard_keys(
        widget_types,
        current_user.is_superuser,
    )
    allowed_dashboards = DashboardConfigProvider.build_allowed_dashboards_list(allowed_keys)
    allowed_dashboards_with_config = []
    for dashboard in allowed_dashboards:
        definition = DASHBOARD_DEFINITIONS.get(dashboard["key"])
        if definition:
            allowed_dashboards_with_config.append({
                **dashboard,
                "stats": definition.get("stats", []),
                "charts": definition.get("charts", []),
            })
        else:
            allowed_dashboards_with_config.append(dashboard)

    from app.core.framework.models.workflow_state import WorkflowState
    result = await db.execute(select(WorkflowState).order_by(WorkflowState.label.asc()))
    workflow_states = [
        {"id": s.id, "label": s.label, "slug": s.slug, "color": s.color}
        for s in result.scalars().all()
    ]

    from pathlib import Path
    from app.infrastructure.settings import BrandingStore
    from app.application.services.branding_service import BrandingService
    uploads_root = Path(settings.UPLOAD_DIR)
    settings_dir = uploads_root / "settings"
    branding_service = BrandingService(
        store=BrandingStore(settings_dir / "branding.json"),
        assets_dir=settings_dir / "branding",
        uploads_root=uploads_root,
    )
    branding_settings = branding_service.get_branding()

    try:
        workspace_context = await WorkspaceService.get_context_payload(
            db,
            current_user,
            requested_workspace_id,
        )
    except APIException:
        workspace_context = None

    from app.core.feature_flags import is_po_enabled

    return {
        "user": _user_payload(user),
        "sidebar": {
            "entities": sidebar_entities,
            "navigation": navigation,
        },
        "permissions": permissions,
        "allowed_dashboards": allowed_dashboards_with_config,
        "workflow_states": workflow_states,
        "branding_settings": branding_settings,
        "workspace_context": workspace_context,
        "feature_flags": {
            "purchase_order_enabled": is_po_enabled(),
        },
    }


_DUMMY_PASSWORD_HASH = hash_password(uuid4().hex)
_REFRESH_COOKIE_PATH = "/api/auth"


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _invalid_credentials() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect username or password",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def _authenticate(db: AsyncSession, identifier: str, password: str) -> User:
    user = await get_user_by_login(db, identifier)
    if user is None:
        verify_password(password, _DUMMY_PASSWORD_HASH)
        raise _invalid_credentials()

    now = datetime.utcnow()
    if user.locked_until and user.locked_until > now:
        retry_after = int((user.locked_until - now).total_seconds()) + 1
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed sign-in attempts. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    is_valid, upgraded_hash = verify_password(password, user.hashed_password)
    if not is_valid:
        user.failed_login_count += 1
        if user.failed_login_count >= settings.LOGIN_MAX_FAILED_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
            user.failed_login_count = 0
        await db.commit()
        raise _invalid_credentials()

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is disabled")

    user.failed_login_count = 0
    user.locked_until = None
    if upgraded_hash:
        user.hashed_password = upgraded_hash
    return user


_LEGACY_REFRESH_COOKIE_PATH = "/"


def _expire_legacy_refresh_cookie(response: Response) -> None:
    # Cookies issued before the path narrowed to /api/auth still live under "/"
    # and shadow the current cookie on refresh requests.
    response.delete_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        path=_LEGACY_REFRESH_COOKIE_PATH,
        secure=settings.REFRESH_TOKEN_COOKIE_SECURE,
        httponly=True,
        samesite=settings.REFRESH_TOKEN_COOKIE_SAMESITE,
    )


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    _expire_legacy_refresh_cookie(response)
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.REFRESH_TOKEN_COOKIE_SECURE,
        samesite=settings.REFRESH_TOKEN_COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path=_REFRESH_COOKIE_PATH,
    )


def _clear_refresh_cookie(response: Response) -> None:
    _expire_legacy_refresh_cookie(response)
    response.delete_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        path=_REFRESH_COOKIE_PATH,
        secure=settings.REFRESH_TOKEN_COOKIE_SECURE,
        httponly=True,
        samesite=settings.REFRESH_TOKEN_COOKIE_SAMESITE,
    )


def _require_trusted_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin and not settings.is_allowed_origin(origin):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Origin not allowed")


def _access_token_response(access_token: str) -> dict:
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }


async def _sign_in(
    request: Request,
    response: Response,
    db: AsyncSession,
    form_data: OAuth2PasswordRequestForm,
    workspace_id: str | None,
) -> dict:
    user = await _authenticate(db, form_data.username, form_data.password)
    tokens = await open_session(
        db,
        user,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    await db.commit()
    _set_refresh_cookie(response, tokens.refresh_token)
    return {
        **_access_token_response(tokens.access_token),
        **(await _build_boot_payload(db, user, workspace_id)),
    }


@router.post("/login")
@limiter.limit(settings.LOGIN_RATE_LIMIT)
async def login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
    workspace_id: str | None = Header(None, alias="X-Workspace-ID"),
):
    """Authenticate, open a server-side session, and return the access token and boot payload."""
    return await _sign_in(request, response, db, form_data, workspace_id)


@router.post("/boot")
@limiter.limit(settings.LOGIN_RATE_LIMIT)
async def boot_info(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
    workspace_id: str | None = Header(None, alias="X-Workspace-ID"),
):
    """Authenticate and return the complete permission-scoped shell boot."""
    return await _sign_in(request, response, db, form_data, workspace_id)


@router.post("/refresh")
async def refresh_token(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Rotate the refresh cookie and issue a new access token."""
    _require_trusted_origin(request)
    refresh_token = request.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")

    _, tokens = await rotate_session(db, refresh_token)
    await db.commit()
    _set_refresh_cookie(response, tokens.refresh_token)
    return _access_token_response(tokens.access_token)


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Revoke the session behind the refresh cookie and clear the cookie."""
    _require_trusted_origin(request)
    refresh_token = request.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not signed in")
    await revoke_session_by_token(db, refresh_token)
    await db.commit()
    _clear_refresh_cookie(response)
    return {"status": "success", "message": "Signed out"}


@router.get("/validate")
async def validate_token(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """Return the user behind the current access token."""
    user = await get_user_by_id(db, current_user.id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return {"status": "success", "user": _user_payload(user)}


@router.get("/boot")
async def boot_session(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    workspace_id: str | None = Header(None, alias="X-Workspace-ID"),
):
    """Return the shell boot payload for the authenticated session."""
    user = await get_user_by_id(db, current_user.id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return await _build_boot_payload(db, user, workspace_id)


@router.get("/me")
async def auth_me(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """Return the authenticated user."""
    user = await get_user_by_id(db, current_user.id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return {"status": "success", "user": _user_payload(user)}
