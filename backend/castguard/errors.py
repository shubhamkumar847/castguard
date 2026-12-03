"""Structured error types for CASTGUARD synthetic replay."""

from __future__ import annotations


class CastguardError(Exception):
    """Base exception carrying a stable machine-readable error code."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class CaseValidationError(CastguardError):
    """Raised when a replay case fails schema or causality validation."""

    def __init__(self, message: str, code: str = "INVALID_CASE") -> None:
        super().__init__(code=code, message=message, status_code=400)


class RequestValidationError(CastguardError):
    """Raised when an API request payload fails validation."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(code=code, message=message, status_code=status_code)


class CaseNotFoundError(CastguardError):
    """Raised when a requested case_id does not exist in the loaded cases."""

    def __init__(self, case_id: str) -> None:
        super().__init__(
            code="UNKNOWN_CASE_ID",
            message=f"Unknown case_id: {case_id!r}",
            status_code=404,
        )
