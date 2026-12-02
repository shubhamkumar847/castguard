"""HTTP/API transport layer for the CASTGUARD synthetic replay service."""

from __future__ import annotations

import json
import logging
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Mapping
from urllib.parse import urlsplit

from .cases import load_cases
from .config import CastguardConfig, load_config
from .core import score_case
from .errors import CaseNotFoundError, CastguardError, RequestValidationError
from .responses import (
    build_cases_response,
    build_error_response,
    build_health_response,
)

LOGGER = logging.getLogger("castguard.http")
ALLOWED_SCORE_REQUEST_FIELDS = frozenset({"case_id", "expected_feature_schema_version"})


def _configure_logging() -> None:
    if not logging.getLogger("castguard").handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(message)s",
        )


def validate_score_request(
    payload: Any, expected_schema_version: str
) -> str:
    """Validate POST /api/v1/reliability/score payload and return case_id."""
    if not isinstance(payload, dict):
        raise RequestValidationError(
            code="INVALID_REQUEST_BODY",
            message="Request body must be a JSON object.",
        )

    unexpected = sorted(set(payload.keys()) - ALLOWED_SCORE_REQUEST_FIELDS)
    if unexpected:
        raise RequestValidationError(
            code="UNEXPECTED_REQUEST_FIELDS",
            message=f"Unexpected request fields: {', '.join(unexpected)}",
        )

    case_id = payload.get("case_id")
    if not isinstance(case_id, str) or not case_id.strip():
        raise RequestValidationError(
            code="CASE_ID_REQUIRED",
            message="A non-empty string 'case_id' is required.",
        )

    if "expected_feature_schema_version" in payload:
        requested_version = payload["expected_feature_schema_version"]
        if not isinstance(requested_version, str) or not requested_version.strip():
            raise RequestValidationError(
                code="INVALID_FEATURE_SCHEMA_VERSION",
                message="'expected_feature_schema_version' must be a non-empty string.",
            )
        if requested_version != expected_schema_version:
            raise RequestValidationError(
                code="UNSUPPORTED_FEATURE_SCHEMA_VERSION",
                message=(
                    f"Unsupported feature schema version {requested_version!r}; "
                    f"expected {expected_schema_version!r}."
                ),
            )

    return case_id


class CastguardService:
    """Stateless-per-request service container holding config and loaded cases."""

    def __init__(
        self,
        config: CastguardConfig,
        cases: Mapping[str, dict[str, Any]],
    ) -> None:
        self.config = config
        self.cases = dict(cases)

    def handle_health(self) -> tuple[int, dict[str, Any]]:
        return 200, build_health_response()

    def handle_list_cases(self) -> tuple[int, dict[str, Any]]:
        return 200, build_cases_response(self.cases)

    def handle_score(self, raw_body: bytes) -> tuple[int, dict[str, Any]]:
        try:
            text = raw_body.decode("utf-8") if raw_body else "{}"
            payload = json.loads(text)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RequestValidationError(
                code="INVALID_JSON",
                message="Request body must be valid UTF-8 JSON.",
            ) from exc

        case_id = validate_score_request(payload, self.config.feature_schema_version)
        if case_id not in self.cases:
            raise CaseNotFoundError(case_id)

        return 200, score_case(self.cases[case_id])


def make_handler(service: CastguardService) -> type[BaseHTTPRequestHandler]:
    """Create a request handler class bound to a specific CastguardService."""

    class CastguardRequestHandler(BaseHTTPRequestHandler):
        def _send_cors_headers(self) -> None:
            origin = self.headers.get("Origin")
            if origin and origin in service.config.allowed_origins:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")

        def _send_json(self, status_code: int, payload: dict[str, Any]) -> int:
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(data)
            return status_code

        def _log_request(
            self, method: str, path: str, status_code: int, started_at: float
        ) -> None:
            duration_ms = round((time.perf_counter() - started_at) * 1000.0, 2)
            LOGGER.info(
                json.dumps(
                    {
                        "method": method,
                        "path": path,
                        "status_code": status_code,
                        "duration_ms": duration_ms,
                    }
                )
            )

        def _read_body(self) -> bytes:
            raw_length = self.headers.get("Content-Length", "0")
            try:
                content_length = int(raw_length)
            except ValueError as exc:
                raise RequestValidationError(
                    code="INVALID_CONTENT_LENGTH",
                    message="Content-Length header must be a non-negative integer.",
                ) from exc
            if content_length < 0:
                raise RequestValidationError(
                    code="INVALID_CONTENT_LENGTH",
                    message="Content-Length header must be a non-negative integer.",
                )
            return self.rfile.read(content_length) if content_length > 0 else b""

        def do_OPTIONS(self) -> None:  # noqa: N802
            started_at = time.perf_counter()
            path = urlsplit(self.path).path
            self.send_response(204)
            self._send_cors_headers()
            origin = self.headers.get("Origin")
            if origin and origin in service.config.allowed_origins:
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Content-Length", "0")
            self.end_headers()
            self._log_request("OPTIONS", path, 204, started_at)

        def do_GET(self) -> None:  # noqa: N802
            started_at = time.perf_counter()
            path = urlsplit(self.path).path
            status_code = 500
            try:
                if path == "/api/v1/health":
                    status_code, payload = service.handle_health()
                    self._send_json(status_code, payload)
                elif path == "/api/v1/cases":
                    status_code, payload = service.handle_list_cases()
                    self._send_json(status_code, payload)
                else:
                    status_code = 404
                    self._send_json(
                        status_code,
                        build_error_response("NOT_FOUND", f"Endpoint not found: {path}"),
                    )
            except CastguardError as exc:
                status_code = exc.status_code
                self._send_json(status_code, build_error_response(exc.code, exc.message))
            except Exception:
                status_code = 500
                self._send_json(
                    status_code,
                    build_error_response("INTERNAL_ERROR", "An internal error occurred."),
                )
            finally:
                self._log_request("GET", path, status_code, started_at)

        def do_POST(self) -> None:  # noqa: N802
            started_at = time.perf_counter()
            path = urlsplit(self.path).path
            status_code = 500
            try:
                if path != "/api/v1/reliability/score":
                    status_code = 404
                    self._send_json(
                        status_code,
                        build_error_response("NOT_FOUND", f"Endpoint not found: {path}"),
                    )
                else:
                    raw_body = self._read_body()
                    status_code, payload = service.handle_score(raw_body)
                    self._send_json(status_code, payload)
            except CastguardError as exc:
                status_code = exc.status_code
                self._send_json(status_code, build_error_response(exc.code, exc.message))
            except Exception:
                status_code = 500
                self._send_json(
                    status_code,
                    build_error_response("INTERNAL_ERROR", "An internal error occurred."),
                )
            finally:
                self._log_request("POST", path, status_code, started_at)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    return CastguardRequestHandler


def create_server(
    config: CastguardConfig | None = None,
    cases: Mapping[str, dict[str, Any]] | None = None,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer with injectable config and cases."""
    resolved_config = load_config() if config is None else config
    resolved_cases = load_cases(resolved_config.cases_path) if cases is None else cases
    service = CastguardService(config=resolved_config, cases=resolved_cases)
    handler_cls = make_handler(service)
    return ThreadingHTTPServer((resolved_config.host, resolved_config.port), handler_cls)


def main(config: CastguardConfig | None = None) -> None:
    """Start the CASTGUARD synthetic replay HTTP server."""
    _configure_logging()
    resolved_config = load_config() if config is None else config
    server = create_server(config=resolved_config)
    host, port = server.server_address
    print(f"CASTGUARD synthetic replay API on http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
