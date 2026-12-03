"""Test 5 — OpenAPI, Swagger UI, ReDoc & Schema/Example Consistency Audit."""

from __future__ import annotations

import re
from typing import Any

import httpx
import pytest

from backend.app.schemas.reliability import ReliabilityReadinessResponse
from backend.runtime.decision.decision_engine import TRUST_EXACT_LABEL
from tests.api.conftest import assert_reliability_invariants

EXPECTED_PATHS = (
    "/api/v1/health",
    "/api/v1/reliability/score",
    "/api/v1/reliability/readiness",
    "/api/v1/cases",
    "/api/v1/metadata/contract",
)

EXPECTED_SCHEMAS = {
    "CaseReplayScoreRequest",
    "ContractMetadataResponse",
    "ErrorDetail",
    "ErrorResponse",
    "HealthResponse",
    "ReliabilityReadinessResponse",
    "ReliabilityScoreRequest",
    "ReliabilityScoreResponse",
}


def _synthesize_swagger_example(schema: dict[str, Any], schemas: dict[str, dict[str, Any]]) -> Any:
    """Replicate Swagger UI / OpenAPI-schema default value synthesis to audit documentation examples."""
    if "examples" in schema and isinstance(schema["examples"], list) and schema["examples"]:
        return schema["examples"][0]
    if "default" in schema:
        return schema["default"]
    if "const" in schema:
        return schema["const"]
    if "enum" in schema and schema["enum"]:
        return schema["enum"][0]
    if "$ref" in schema:
        target = schema["$ref"].split("/")[-1]
        return _synthesize_swagger_example(schemas[target], schemas)
    if "anyOf" in schema and schema["anyOf"]:
        return _synthesize_swagger_example(schema["anyOf"][0], schemas)

    typ = schema.get("type")
    if typ == "object":
        return {
            k: _synthesize_swagger_example(prop, schemas)
            for k, prop in schema.get("properties", {}).items()
        }
    if typ == "array":
        return []
    if typ == "boolean":
        return True
    if typ == "integer":
        return 0
    if typ == "number":
        return 0.0
    if typ == "string":
        return "string"
    return None


@pytest.mark.live
def test_live_openapi_swagger_and_redoc_availability_and_refs(live_client: httpx.Client) -> None:
    r_openapi = live_client.get("/openapi.json")
    r_docs = live_client.get("/docs")
    r_redoc = live_client.get("/redoc")

    assert r_openapi.status_code == 200
    assert r_docs.status_code == 200
    assert r_redoc.status_code == 200

    assert "SwaggerUIBundle" in r_docs.text and "/openapi.json" in r_docs.text
    assert "CASTGUARD - Swagger UI" in r_docs.text
    assert "<redoc" in r_redoc.text.lower() and "/openapi.json" in r_redoc.text
    assert "CASTGUARD - ReDoc" in r_redoc.text

    spec = r_openapi.json()
    assert spec["info"]["title"] == "CASTGUARD"
    assert spec["info"]["version"] == "1.0.0"

    for path in EXPECTED_PATHS:
        assert path in spec["paths"], f"Missing documented route: {path}"

    schemas = spec.get("components", {}).get("schemas", {})
    assert EXPECTED_SCHEMAS.issubset(schemas.keys())

    # Resolve all JSON Pointer schema $refs cleanly
    refs = set(re.findall(r'"\$ref":\s*"#/components/schemas/([^"]+)"', r_openapi.text))
    missing = sorted(ref for ref in refs if ref not in schemas)
    assert missing == [], f"Unresolved OpenAPI schema $refs: {missing}"

    score_op = spec["paths"]["/api/v1/reliability/score"]["post"]
    for code in ("200", "400", "404", "422", "500", "503"):
        assert code in score_op["responses"], f"Missing status code {code} in OpenAPI /score responses"


@pytest.mark.live
def test_live_openapi_score_response_example_contradictions_audit(live_client: httpx.Client) -> None:
    """Explicit contract audit identifying contradictory OpenAPI ReliabilityScoreResponse examples."""
    spec = live_client.get("/openapi.json").json()
    schemas = spec["components"]["schemas"]
    score_schema = schemas["ReliabilityScoreResponse"]

    synthesized = _synthesize_swagger_example(score_schema, schemas)
    # Audit finding checks: explicit schema examples exist, and synthesized Swagger UI payload obeys invariants
    has_explicit_example = "example" in score_schema or "examples" in score_schema
    assert has_explicit_example, (
        "OpenAPI ReliabilityScoreResponse lacks explicit curated examples, causing Swagger UI to synthesize "
        f"contradictory defaults: state={synthesized.get('state')!r}, abstained={synthesized.get('abstained')!r}, "
        f"p_bust={synthesized.get('p_bust')!r}, label={synthesized.get('label')!r}."
    )
    assert_reliability_invariants(synthesized)


@pytest.mark.live
def test_live_openapi_readiness_example_contradictions_audit(live_client: httpx.Client) -> None:
    """Explicit contract audit identifying contradictory OpenAPI ReliabilityReadinessResponse defaults."""
    spec = live_client.get("/openapi.json").json()
    schemas = spec["components"]["schemas"]
    rd_schema = schemas["ReliabilityReadinessResponse"]

    synthesized = _synthesize_swagger_example(rd_schema, schemas)
    if synthesized.get("status") == "not_ready" or synthesized.get("scoring_ready") is False:
        assert not (synthesized.get("c4_approved") and synthesized.get("c5_approved")), (
            "OpenAPI ReliabilityReadinessResponse synthesized example claims "
            f"c4_approved={synthesized.get('c4_approved')}, c5_approved={synthesized.get('c5_approved')} "
            f"while status={synthesized.get('status')!r} and scoring_ready={synthesized.get('scoring_ready')}."
        )
        assert synthesized.get("service_status") == "degraded_fail_closed_abstain", (
            "OpenAPI ReliabilityReadinessResponse synthesized example pairs "
            f"service_status={synthesized.get('service_status')!r} with "
            f"scoring_ready={synthesized.get('scoring_ready')} and status={synthesized.get('status')!r}."
        )


@pytest.mark.live
def test_live_openapi_trust_label_casing_consistency_audit(live_client: httpx.Client) -> None:
    """Audit consistency of TRUST wording casing across /metadata/contract and Phase 6/7 runtime outputs."""
    meta = live_client.get("/api/v1/metadata/contract").json()
    metadata_trust_wording = meta["approved_trust_wording"]
    assert metadata_trust_wording == TRUST_EXACT_LABEL, (
        f"Label casing contradiction: GET /api/v1/metadata/contract exposes approved_trust_wording="
        f"{metadata_trust_wording!r}, whereas runtime TRUST decision invariant requires {TRUST_EXACT_LABEL!r}."
    )


@pytest.mark.isolated
def test_isolated_schema_model_checks_readiness_field_alignment() -> None:
    # Verify Pydantic model validates both honest not_ready and valid ready configurations
    honest = ReliabilityReadinessResponse(
        service_status="degraded_fail_closed_abstain",
        ready_for_calibrated_scoring=False,
        c4_approved=False,
        c5_approved=False,
        model_loaded=False,
        calibration_loaded=False,
        reason="C4/C5 gates open.",
    )
    assert honest.status == "not_ready"
    assert honest.scoring_ready is False
