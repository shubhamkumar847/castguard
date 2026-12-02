"""FastAPI application factory and Uvicorn ASGI entrypoint for CASTGUARD Phase 1."""

from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import api_router
from backend.app.core.config import Settings, get_settings
from backend.app.services.reliability_service import load_runtime_artifacts
from backend.app.core.exceptions import register_exception_handlers
from backend.app.core.logging import (
    configure_logging,
    reset_correlation_id,
    sanitize_correlation_id,
    set_correlation_id,
)

logger = logging.getLogger("castguard.app")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    cfg = settings or get_settings()
    configure_logging(cfg.log_level)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "Starting CASTGUARD backend foundation",
            extra={"environment": cfg.environment, "version": cfg.app_version},
        )
        yield
        logger.info(
            "Shutting down CASTGUARD backend foundation",
            extra={"environment": cfg.environment, "version": cfg.app_version},
        )

    application = FastAPI(
        title=cfg.app_name,
        description=(
            "CASTGUARD Forecast Reliability Intelligence API (Phase 7 Serving Architecture). "
            "Evaluates calibrated P(BUST) reliability of GEFSv12 forecasts cleanly without generating "
            "weather forecasts, flood predictions, or safety declarations. Fails closed to ABSTAIN "
            "while C4/C5 approvals remain OPEN."
        ),
        version=cfg.app_version,
        lifespan=lifespan,
        # Always keep FastAPI/Starlette traceback rendering disabled in HTTP responses.
        debug=False,
    )
    application.state.settings = cfg
    application.state.artifact_state = load_runtime_artifacts(cfg)

    @application.middleware("http")
    async def correlation_and_access_logging(request: Request, call_next) -> Response:
        cid = sanitize_correlation_id(request.headers.get("X-Correlation-ID"))
        request.state.correlation_id = cid
        token = set_correlation_id(cid)
        started = time.perf_counter()
        try:
            response = await call_next(request)
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            response.headers["X-Correlation-ID"] = cid
            logger.info(
                "%s %s -> %s (%.2f ms)",
                request.method,
                request.url.path,
                response.status_code,
                elapsed_ms,
            )
            return response
        finally:
            reset_correlation_id(token)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Correlation-ID"],
        expose_headers=["X-Correlation-ID"],
    )

    register_exception_handlers(application)
    application.include_router(api_router, prefix=cfg.api_v1_prefix)
    return application


app = create_app()
