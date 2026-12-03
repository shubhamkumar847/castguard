"""Global FastAPI exception handlers preventing stack-trace or secret leakage."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.core.logging import get_correlation_id, reset_correlation_id, set_correlation_id
from backend.app.core.security import ForbiddenError, UnauthorizedError
from backend.app.repositories.case_repository import (
    CaseRepositoryError,
    InvalidCaseIdError,
    UnknownCaseError,
)
from backend.app.schemas.common import ErrorDetail, ErrorResponse
from backend.app.services.reliability_orchestrator import ArtifactDependencyUnavailableError
from backend.app.utils.redaction import redact_text

logger = logging.getLogger("castguard.exceptions")


def _resolve_correlation_id(request: Request) -> str:
    """Resolve correlation ID from request state (survives outer error middleware unwind)."""
    cid = getattr(request.state, "correlation_id", None)
    return cid if isinstance(cid, str) and cid else get_correlation_id()


def register_exception_handlers(app: FastAPI) -> None:
    """Attach safe, sanitized JSON exception handlers to the FastAPI instance."""

    @app.exception_handler(UnauthorizedError)
    async def unauthorized_handler(request: Request, _exc: UnauthorizedError) -> JSONResponse:
        cid = _resolve_correlation_id(request)
        body = ErrorResponse(
            code="UNAUTHORIZED",
            message="Authentication credentials are missing or invalid.",
            correlation_id=cid,
        )
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content=body.model_dump(),
            headers={"X-Correlation-ID": cid, "WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(ForbiddenError)
    async def forbidden_handler(request: Request, _exc: ForbiddenError) -> JSONResponse:
        cid = _resolve_correlation_id(request)
        body = ErrorResponse(
            code="FORBIDDEN",
            message="Insufficient permissions for this endpoint.",
            correlation_id=cid,
        )
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content=body.model_dump(),
            headers={"X-Correlation-ID": cid},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        cid = _resolve_correlation_id(request)
        errs = exc.errors()
        is_malformed_json = any(str(err.get("type", "")).startswith("json_invalid") for err in errs)
        details = []
        for err in errs:
            loc = ".".join(str(part) for part in err.get("loc", []))
            details.append(
                ErrorDetail(
                    code=str(err.get("type", "validation_error"))[:64],
                    message=redact_text(str(err.get("msg", "Invalid input.")))[:256],
                    field=loc[:128] if loc else None,
                )
            )
        body = ErrorResponse(
            code="MALFORMED_JSON" if is_malformed_json else "VALIDATION_ERROR",
            message="Malformed JSON request body." if is_malformed_json else "Request validation failed.",
            correlation_id=cid,
            details=details,
        )
        return JSONResponse(
            status_code=(
                status.HTTP_400_BAD_REQUEST if is_malformed_json else status.HTTP_422_UNPROCESSABLE_CONTENT
            ),
            content=body.model_dump(),
            headers={"X-Correlation-ID": cid},
        )

    @app.exception_handler(InvalidCaseIdError)
    async def invalid_case_id_handler(request: Request, _exc: InvalidCaseIdError) -> JSONResponse:
        cid = _resolve_correlation_id(request)
        body = ErrorResponse(
            code="INVALID_CASE_ID",
            message="Case identifier format is invalid or violates safety constraints.",
            correlation_id=cid,
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=body.model_dump(),
            headers={"X-Correlation-ID": cid},
        )

    @app.exception_handler(UnknownCaseError)
    async def unknown_case_handler(request: Request, _exc: UnknownCaseError) -> JSONResponse:
        cid = _resolve_correlation_id(request)
        body = ErrorResponse(
            code="CASE_NOT_FOUND",
            message="Requested replay case identifier was not found in the trusted repository.",
            correlation_id=cid,
        )
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=body.model_dump(),
            headers={"X-Correlation-ID": cid},
        )

    @app.exception_handler(CaseRepositoryError)
    async def repository_integrity_handler(request: Request, _exc: CaseRepositoryError) -> JSONResponse:
        cid = _resolve_correlation_id(request)
        body = ErrorResponse(
            code="CASE_REPOSITORY_UNAVAILABLE",
            message="Trusted replay case could not be verified for safe scoring.",
            correlation_id=cid,
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=body.model_dump(),
            headers={"X-Correlation-ID": cid},
        )

    @app.exception_handler(ArtifactDependencyUnavailableError)
    async def artifact_unavailable_handler(
        request: Request, _exc: ArtifactDependencyUnavailableError
    ) -> JSONResponse:
        cid = _resolve_correlation_id(request)
        body = ErrorResponse(
            code="ARTIFACT_DEPENDENCY_UNAVAILABLE",
            message="Verified scoring model or calibration dependency is unavailable.",
            correlation_id=cid,
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=body.model_dump(),
            headers={"X-Correlation-ID": cid},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        cid = _resolve_correlation_id(request)
        safe_msg = redact_text(str(exc.detail or "HTTP error."))[:256]
        body = ErrorResponse(
            code=f"HTTP_{exc.status_code}",
            message=safe_msg,
            correlation_id=cid,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=body.model_dump(),
            headers={"X-Correlation-ID": cid},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        cid = _resolve_correlation_id(request)
        token = set_correlation_id(cid)
        try:
            logger.exception(
                "Unhandled backend exception while processing %s %s",
                request.method,
                request.url.path,
                exc_info=exc,
            )
        finally:
            reset_correlation_id(token)
        body = ErrorResponse(
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected internal error occurred.",
            correlation_id=cid,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=body.model_dump(),
            headers={"X-Correlation-ID": cid},
        )
