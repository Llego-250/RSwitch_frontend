import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlmodel import Session, select

from app.api_docs import (
    API_DESCRIPTION,
    API_VERSION,
    LICENSE_INFO,
    SWAGGER_UI_PARAMETERS,
    TAGS_METADATA,
    install_openapi,
)
from app.config import DEMO_PASSWORD, settings
from app.core.errors import register_error_handlers
from app.core.headers import SecurityHeadersMiddleware
from app.core.metrics import MetricsMiddleware
from app.core.ratelimit import RateLimitMiddleware
from app.core.request_queue import RequestQueueMiddleware
from app.core.security import hash_password, password_policy, password_problems
from app.db import engine, init_db
from app.models.enums import UserRole
from app.models.user import User
from app.routers import (
    alerts,
    auth,
    compliance,
    dashboard,
    documents,
    governance,
    inclusion,
    integrations,
    issues,
    notifications,
    participants,
    pipelines,
    reports,
    settings as settings_router,
    submissions,
    templates,
    users,
)
from app.services.scheduler import start_scheduler
from app.storage import check_storage, init_bucket

log = logging.getLogger("rdip")

app = FastAPI(
    title="RDIP API",
    version=API_VERSION,
    description=API_DESCRIPTION,
    openapi_tags=TAGS_METADATA,
    license_info=LICENSE_INFO,
    swagger_ui_parameters=SWAGGER_UI_PARAMETERS,
)
# Swagger UI at /docs, ReDoc at /redoc, the spec at /openapi.json.
install_openapi(app)
# SRS §20: structured validation errors, no internals in 500s.
register_error_handlers(app)

app.add_middleware(RequestQueueMiddleware, limit=settings.max_active_requests)
app.add_middleware(RateLimitMiddleware)
# §15.3 System Health: uptime and 5xx rate of this API instance.
app.add_middleware(MetricsMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
    # Lets the browser read the report filename on downloads.
    expose_headers=["Content-Disposition", "X-Report-Run-Id"],
)

CORE_ROUTERS = (auth.router, participants.router, templates.router, submissions.router, integrations.router,
                documents.router, issues.router, reports.router, users.router, settings_router.router,
                notifications.router, compliance.router, pipelines.shared_router, dashboard.router)
EXTENDED_ROUTERS = (governance.router, alerts.router, pipelines.router, inclusion.router)


def include_routers(api: FastAPI, *, extended: bool) -> None:
    for router in CORE_ROUTERS + (EXTENDED_ROUTERS if extended else ()):
        api.include_router(router)


include_routers(app, extended=settings.rdip_enable_extended_modules)


def _first_admin_password(session: Session) -> str:
    password = settings.bootstrap_admin_password
    if not settings.is_production:
        return password or DEMO_PASSWORD
    if password == DEMO_PASSWORD or password_problems(password, password_policy(session)):
        raise RuntimeError("Set BOOTSTRAP_ADMIN_PASSWORD to a private password that meets the password policy")
    return password


def _seed_admin() -> None:
    with Session(engine) as session:
        if session.exec(select(User)).first():
            return
        session.add(
            User(
                email=settings.bootstrap_admin_email.strip().lower(),
                full_name="RDIP Admin",
                hashed_password=hash_password(_first_admin_password(session)),
                role=UserRole.technical,
            )
        )
        session.commit()


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    init_bucket()
    _seed_admin()
    app.state.scheduler = start_scheduler()


@app.get("/health", tags=["System"], summary="Check the service is running")
def health():
    """Public. Returns `{"status": "ok"}` while the API is up; used by load balancers and monitoring."""
    return {"status": "ok"}


def check_database() -> None:
    with Session(engine) as session:
        session.execute(text("SELECT 1"))


@app.get("/health/ready", tags=["System"], summary="Check the database and file storage")
def ready():
    """Public. 503 while a dependency is down; names the dependency, never the reason."""
    checks = {}
    for name, check in (("database", check_database), ("storage", check_storage)):
        try:
            check()
            checks[name] = "ok"
        except Exception:
            log.exception("Readiness check failed: %s", name)
            checks[name] = "failed"
    healthy = set(checks.values()) == {"ok"}
    return JSONResponse({"status": "ready" if healthy else "unavailable", "checks": checks}, 200 if healthy else 503)
