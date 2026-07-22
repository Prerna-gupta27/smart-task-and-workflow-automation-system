"""
STWAS — Smart Task & Workflow Automation System
FastAPI application entry point.

Wires together all modules, registers routers, exception handlers,
middleware, and startup/shutdown events.
"""
import time
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.common.exceptions import register_exception_handlers
from app.common.logging_config import configure_logging
from app.config import settings

# ─── Configure Logging ────────────────────────────────────────────────────────
configure_logging(debug=settings.debug)
logger = structlog.get_logger(__name__)


# ─── Lifespan (replaces deprecated @app.on_event) ─────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(
        "STWAS starting",
        version=settings.app_version,
        environment=settings.environment,
        debug=settings.debug,
    )
    yield
    # Shutdown
    from app.database import engine
    await engine.dispose()
    logger.info("STWAS shutdown complete")


# ─── FastAPI Application ──────────────────────────────────────────────────────
app = FastAPI(
    lifespan=lifespan,
    title="STWAS — Smart Task & Workflow Automation System",
    description="""
## Smart Task & Workflow Automation System

A production-grade API for managing **projects**, **tasks**, **teams**, and **workflows**
with built-in notification, reporting, and role-based access control.

### Key Features
- 🔐 **JWT Authentication** with access + refresh tokens
- 👥 **Role-Based Access Control** (Admin / Manager / Employee)
- 📋 **Project & Task Management** with priority levels
- ⚙️  **Workflow Engine** — state machine (pending → in_progress → review → completed)
- 🔔 **Notification Queue** — FIFO processing, email delivery via Celery
- 📊 **Reporting** — productivity, team performance, project status
- 🏗️ **Custom Data Structures** — Queue, Stack, HashMap, Priority Queue, Graph

### Data Structures Used
| Structure | Use Case |
|---|---|
| Queue (FIFO) | Notification processing |
| Stack (LIFO) | Task history & rollback |
| HashMap | Session management |
| Priority Queue (Heap) | Task urgency ordering |
| Graph (DAG) | Task dependency management |
    """,
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    contact={"name": "STWAS Team", "email": "support@stwas.com"},
    license_info={"name": "MIT"},
)

# ─── Middleware ────────────────────────────────────────────────────────────────
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next) -> Response:
    """Log each request with method, path, status code, and duration."""
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    logger.info(
        "HTTP request",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=duration_ms,
    )
    return response


# ─── Exception Handlers ───────────────────────────────────────────────────────
register_exception_handlers(app)

# ─── Router Registration ──────────────────────────────────────────────────────
from app.auth.router import router as auth_router
from app.user_management.router import router as user_router
from app.project_management.router import router as project_router
from app.task_management.router import router as task_router
from app.workflow_engine.router import router as workflow_router
from app.notification_service.router import router as notification_router
from app.reporting_service.router import router as report_router

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(project_router)
app.include_router(task_router)
app.include_router(workflow_router)
app.include_router(notification_router)
app.include_router(report_router)




# ─── Health Check ─────────────────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """Basic health check — returns service status."""
    return {
        "status": "healthy",
        "service": "STWAS",
        "version": settings.app_version,
        "environment": settings.environment,
    }


@app.get("/", tags=["Root"])
async def root() -> dict:
    """API root — links to documentation."""
    return {
        "message": "Welcome to STWAS — Smart Task & Workflow Automation System",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
        "version": settings.app_version,
    }
