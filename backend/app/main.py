import asyncio
import time
import logging
from urllib.parse import urlparse
from contextlib import asynccontextmanager
import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.infrastructure.rate_limit import limiter
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from slowapi.middleware import SlowAPIMiddleware
from starlette.requests import Request
from app.core.config import settings
from app.core.database import (
    async_session_maker,
    init_db,
    verify_workspace_schema,
)
from app.core.seed import run_seeds
from app.core.loader import load_modules
from app.core.exceptions import register_exception_handlers
from app.application.services.notifications.socketio import sio
from app.application.services.notifications.realtime import notification_realtime_broker
from app.api.router import MODULE_LABELS

if settings.SENTRY_DSN:
    import sentry_sdk

    def scrub_sentry_event(event, hint):
        event.pop("user", None)
        event.pop("extra", None)
        event.pop("request", None)
        event.pop("breadcrumbs", None)
        event.pop("contexts", None)
        event.pop("tags", None)
        event.pop("transaction", None)
        event.pop("logentry", None)
        event["message"] = "Application error"
        for exception in (event.get("exception") or {}).get("values", []):
            exception["value"] = "Application error"
        return event

    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.SENTRY_ENVIRONMENT,
        send_default_pii=False,
        before_send=scrub_sentry_event,
    )

# Configure slow_queries logger
logging.getLogger("slow_queries").setLevel(logging.WARNING)


class TimingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        duration = time.time() - start
        if duration > 0.5:  # log anything over 500ms
            print(f"SLOW REQUEST: {request.method} {request.url.path} took {duration*1000:.0f}ms")
        return response

class RequestTimeoutMiddleware(BaseHTTPMiddleware):
    """Bounded server-side request duration.

    Long-lived streaming endpoints are exempt: they hold the response open by
    design. When a request exceeds the budget the downstream task is cancelled
    (rolling back any open transaction through normal dependency teardown) and
    the client receives a 504.
    """

    EXEMPT_PREFIXES = ("/api/notifications/stream",)

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS" or request.url.path.startswith(self.EXEMPT_PREFIXES):
            return await call_next(request)
        try:
            async with asyncio.timeout(settings.REQUEST_TIMEOUT_SECONDS):
                return await call_next(request)
        except TimeoutError:
            return JSONResponse(
                status_code=504,
                content={
                    "status": "error",
                    "message": "The request took too long to complete. Please try again.",
                },
            )


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load all module models (dynamic)
    load_modules()

    public_url = urlparse(settings.PUBLIC_APP_URL)
    if settings.SENTRY_ENVIRONMENT.lower() == "production" and (
        public_url.scheme != "https" or public_url.hostname in {"localhost", "127.0.0.1", "::1"}
    ):
        logging.getLogger(__name__).warning(
            "PUBLIC_APP_URL is not an HTTPS public URL; registration invitation links may be incorrect"
        )

    from app.application.services.registration_maintenance import purge_registration_data_job
    from app.application.services.scheduling.job_registry import job_registry
    job_registry.register(
        "purge_registration_data",
        purge_registration_data_job,
        cron_expression="daily",
        description="Purge expired and consumed registration data",
        enabled=True,
        replace_existing=True,
    )
    # Server actions and hooks are now auto-discovered by the module loader
    # via hooks.py register_hooks() in each module
    
    await verify_workspace_schema()
    await init_db()
    await verify_workspace_schema()
    if settings.RUN_SEEDS:
        async with async_session_maker() as db:
            await run_seeds(db)
    else:
        from app.core.seeds.workspaces import seed_workspaces
        from app.core.seeds.task_types import seed_task_types
        from app.core.seeds.workflow_actions import seed_workflow_actions
        from app.core.seeds.workflow_states import seed_workflow_states
        from app.core.seeds.workflows import seed_workflows
        from app.modules.inventory.workflows import seed_inventory_workflows

        async with async_session_maker() as db:
            await seed_workspaces(db)
            await seed_task_types(db)
            await seed_workflow_states(db)
            await seed_workflow_actions(db)
            await seed_workflows(db)
            await seed_inventory_workflows(db)

    # Initialize scheduler through application service
    from app.application.services.scheduling.app_initialization_service import AppInitializationService
    app_init_service = AppInitializationService()
    app_init_service.initialize_scheduler()

    yield

    # Shutdown scheduler and realtime listener on app exit
    app_init_service.shutdown_scheduler()
    await notification_realtime_broker.shutdown()


fastapi_app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    openapi_tags=[
        {"name": v["label"], "description": v["description"]}
        for v in MODULE_LABELS.values()
    ] + [
        {"name": "System",   "description": "Authentication, user management, workflows, and infrastructure endpoints."},
        {"name": "Features", "description": "Product features: diagram, calendar, search, comments, and more."},
        {"name": "App",      "description": "Cross-domain platform features: dashboards, reports, stock counts."},
    ],
)

# Register custom exception handlers
register_exception_handlers(fastapi_app)

fastapi_app.state.limiter = limiter
fastapi_app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=settings.cors_localhost_regex,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With", "X-Workspace-ID"],
    expose_headers=["Content-Disposition"],
)

fastapi_app.add_middleware(SlowAPIMiddleware)
fastapi_app.add_middleware(TimingMiddleware)
fastapi_app.add_middleware(RequestTimeoutMiddleware)
fastapi_app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Consolidated API routes
from app.api.router import api_router

# Register master router
fastapi_app.include_router(api_router, prefix="/api")


@fastapi_app.get("/")
async def root():
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "running"
    }


@fastapi_app.get("/health")
async def health():
    from sqlalchemy import text
    from app.core.database import async_session_maker

    db_ok = False
    db_version = None
    try:
        async with async_session_maker() as session:
            row = await session.execute(text("SELECT version()"))
            db_version = row.scalar()
            db_ok = True
    except Exception as e:
        db_version = str(e)

    return {
        "status": "healthy" if db_ok else "degraded",
        "database": {"connected": db_ok, "version": db_version},
    }



app = socketio.ASGIApp(sio, fastapi_app)