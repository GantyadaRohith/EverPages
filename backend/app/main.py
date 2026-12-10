"""EverPages FastAPI application entry point."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_v1_router
from app.core.config import settings
from app.core.encryption import ensure_content_encryption_ready
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.database.indexes import init_indexes
from app.database.manager import DatabaseManager
import os  # add to the imports at the top of main.py if it isn't there
from app.services.heartbeat import Heartbeat # add to the imports at the top

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Own the MongoDB client for the whole application lifetime."""
    setup_logging(settings.log_level)
    logger = logging.getLogger("everpages.startup")

    if settings.is_production and settings.secret_key.startswith("dev-only"):
        raise RuntimeError("SECRET_KEY must be set in production.")
    ensure_content_encryption_ready(settings)
    if settings.is_production and not settings.email_configured:
        logger.warning(
            "SMTP is not configured in production; verification and reset links "
            "cannot be delivered and due letters stay scheduled"
        )

    manager = DatabaseManager(settings)
    app.state.db_manager = manager

    try:
        await manager.connect()
        if settings.mongodb_create_indexes:
            report = await init_indexes(manager.database)
            logger.info(
                "database indexes verified",
                extra={"collections": len(report), "indexes": sum(map(len, report.values()))},
            )
    except Exception as exc:
        # Keep serving so /api/v1/health/database can report the failure.
        logger.error("MongoDB unavailable at startup", extra={"error": str(exc)})
        if settings.mongodb_required:
            await manager.disconnect()
            raise

    # Optional keep-alive: small DB write + self ping (see HEARTBEAT_* variables).
    heartbeat: Heartbeat | None = None
    if os.getenv("HEARTBEAT_ENABLED", "false").strip().lower() == "true":
        heartbeat = Heartbeat(
            get_db=lambda: manager.database,
            interval_seconds=int(os.getenv("HEARTBEAT_INTERVAL_SECONDS", "600")),
            self_url=os.getenv("RENDER_EXTERNAL_URL"),
        )
        heartbeat.start()
        logger.info("heartbeat enabled")

    logger.info(
        "EverPages API ready",
        extra={"environment": settings.app_env, "version": settings.app_version},
    )
    try:
        yield
    finally:
        if heartbeat is not None:
            await heartbeat.stop()
        await manager.disconnect()
        logger.info("EverPages API stopped")


def create_app() -> FastAPI:
    """Application factory. Tests use this to build isolated instances."""
    app = FastAPI(
        title=settings.api_title,
        description=settings.api_description,
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "X-Request-ID",
            "X-Scheduler-Token",
        ],
        expose_headers=["X-Request-ID"],
        max_age=600,
    )

    from app.middleware.request_context import RequestContextMiddleware

    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)

    @app.get("/", include_in_schema=False)
    async def root() -> JSONResponse:
        return JSONResponse(
            {
                "service": settings.app_name,
                "version": settings.app_version,
                "docs": "/docs",
                "health": f"{settings.api_v1_prefix}/health",
            }
        )

    return app


app = create_app()
