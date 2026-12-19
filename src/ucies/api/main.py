"""FastAPI application for UCIES REST API."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from ucies.api.config import get_settings
from ucies.api.routes import (
    episodic,
    evidence,
    gates,
    halt,
    health,
    knowledge,
    procedural,
    recommendations,
    semantic,
    ujis,
    utility,
    working,
)
from ucies.api.schemas import ErrorResponse
from ucies.interface import GovernedInterface
from ucies.stores import StoreRegistry, get_store_registry, set_store_registry

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    app.state.interface = GovernedInterface(get_store_registry())
    app.state.settings = get_settings()
    yield
    # Shutdown - no cleanup needed for SQLite stores


def settings_data_dir() -> Path:
    """Resolve the configured data directory (Settings.data_dir)."""
    return Path(get_settings().data_dir)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    # Wire the configured data dir into the store registry BEFORE the app
    # starts, so stores create their SQLite files under it (not cwd/data).
    set_store_registry(StoreRegistry(settings_data_dir()))

    app = FastAPI(
        title="UCIES Ω∞ API",
        description="Constitutional Governance Framework for Intelligence Systems - REST API",
        version="0.1.0",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Constitutional halt checking middleware
    @app.middleware("http")
    async def constitutional_halt_middleware(request: Request, call_next):
        """Check for constitutional halt before processing requests."""
        interface: GovernedInterface = request.app.state.interface
        halt_status = interface.halt_status()
        if halt_status.is_halted and request.url.path not in [
            "/health",
            "/halt/status",
            "/halt/review",
        ]:
            return JSONResponse(
                status_code=503,
                content={
                    "error": "Constitutional halt active",
                    "gate": halt_status.halt_gate,
                    "reason": halt_status.halt_reason,
                    "timestamp": halt_status.halt_timestamp.isoformat()
                    if halt_status.halt_timestamp
                    else None,
                },
            )
        return await call_next(request)

    # Caller identity middleware
    @app.middleware("http")
    async def caller_identity_middleware(request: Request, call_next):
        """Extract and validate caller identity from headers.

        Fail closed: when settings.require_caller_identity is on, a request
        without X-Caller-Identity is rejected with 401.
        """
        # Caller identity is optional for health checks and docs
        if request.url.path in ["/health", "/docs", "/redoc", "/openapi.json"]:
            return await call_next(request)

        if settings.require_caller_identity:
            caller_identity = request.headers.get("X-Caller-Identity")
            if not caller_identity:
                return JSONResponse(
                    status_code=401,
                    content={
                        "error": "Missing caller identity",
                        "detail": "X-Caller-Identity header is required",
                    },
                )
        else:
            caller_identity = request.headers.get("X-Caller-Identity", "")

        # Validate authority level if provided (fail closed: missing/invalid
        # authority is treated as level 0, the lowest; A5+ routes therefore
        # require an explicit, valid header).
        authority_header = request.headers.get("X-Authority-Level")
        authority = 0
        if authority_header:
            try:
                authority = int(authority_header)
                if not 0 <= authority <= 7:
                    return JSONResponse(
                        status_code=400,
                        content={
                            "error": "Invalid authority level",
                            "detail": "Authority level must be between 0 and 7",
                        },
                    )
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={
                        "error": "Invalid authority level",
                        "detail": "Authority level must be an integer",
                    },
                )

        # Store caller identity in request state for route handlers
        request.state.caller_identity = caller_identity
        request.state.authority_level = authority

        return await call_next(request)

    # Global exception handler: unexpected errors return the standard
    # ErrorResponse shape (JSON) instead of FastAPI's default HTML 500.
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.error(
            "Unhandled error on %s %s: %s",
            request.method,
            request.url.path,
            exc,
            exc_info=True,  # noqa: LOG014 - FastAPI calls this handler outside an active except block; exc_info is required for the traceback
        )
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error="Internal server error",
                detail=str(exc) if settings.debug else None,
            ).model_dump(),
        )

    # Include routers
    app.include_router(health.router, tags=["Health"])
    app.include_router(evidence.router, prefix="/evidence", tags=["Evidence (MEM-E)"])
    app.include_router(working.router, prefix="/working", tags=["Working Memory (MEM-W)"])
    app.include_router(episodic.router, prefix="/episodic", tags=["Episodic Memory (MEM-P)"])
    app.include_router(knowledge.router, prefix="/knowledge", tags=["Knowledge Memory (MEM-K)"])
    app.include_router(semantic.router, prefix="/semantic", tags=["Semantic Memory (MEM-D)"])
    app.include_router(procedural.router, prefix="/procedural", tags=["Procedural Memory (MEM-M)"])
    app.include_router(utility.router, prefix="/utility", tags=["Utility Memory (MEM-U)"])
    app.include_router(gates.router, prefix="/gates", tags=["CACA Gates"])
    app.include_router(halt.router, prefix="/halt", tags=["Constitutional Halt"])
    app.include_router(recommendations.router, prefix="/recommendations", tags=["Recommendations"])
    app.include_router(ujis.router, prefix="/ujis", tags=["UJIS Integration (ISS-021)"])

    return app


app = create_app()
