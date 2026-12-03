import copy
import json
import logging
import sys
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).parents[1] / "backend"))

from castguard.cases import load_case, validate_case
from castguard.config import CastguardConfig, load_config
from castguard.core import score_case
from castguard.errors import CaseValidationError
from castguard.server import create_server

CASE_PATH = Path(__file__).parents[1] / ".brain/.testdata/v1/replay_case.json"
RESPONSE_SCHEMA_PATH = (
    Path(__file__).parents[1] / ".brain/.work/contracts/v1/response.schema.json"
)


def _make_case(**overrides) -> dict:
    case = json.loads(CASE_PATH.read_text(encoding="utf-8"))
    for key, value in overrides.items():
        if key == "features" and isinstance(value, dict):
            merged = dict(case["features"])
            merged.update(value)
            case["features"] = merged
        elif key == "verification" and isinstance(value, dict):
            merged = dict(case.get("verification") or {})
            merged.update(value)
            case["verification"] = merged
        else:
            case[key] = value
    return case


def _http_request(
    url: str,
    method: str = "GET",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], dict]:
    req_headers = dict(headers or {})
    if body is not None and "Content-Type" not in req_headers:
        req_headers["Content-Type"] = "application/json"
    req = Request(url, data=body, headers=req_headers, method=method)
    try:
        with urlopen(req, timeout=5) as resp:
            payload = json.loads(resp.read().decode("utf-8") or "{}")
            return resp.status, dict(resp.headers), payload
    except HTTPError as err:
        with err:
            payload = json.loads(err.read().decode("utf-8") or "{}")
            return err.code, dict(err.headers), payload


def _assert_matches_response_schema(testcase: unittest.TestCase, resp: dict) -> None:
    schema = json.loads(RESPONSE_SCHEMA_PATH.read_text(encoding="utf-8"))
    allowed_keys = set(schema["properties"].keys())
    if schema.get("additionalProperties") is False:
        testcase.assertEqual(
            set(resp.keys()) - allowed_keys,
            set(),
            f"Unexpected keys in response: {set(resp.keys()) - allowed_keys}",
        )

    for required_field in schema["required"]:
        testcase.assertIn(required_field, resp)

    testcase.assertIsInstance(resp["prediction_id"], str)
    testcase.assertIsInstance(resp["case_id"], str)
    testcase.assertGreaterEqual(len(resp["case_id"]), 1)
    datetime.fromisoformat(resp["issue_time"].replace("Z", "+00:00"))
    datetime.fromisoformat(resp["valid_time"].replace("Z", "+00:00"))
    testcase.assertIsInstance(resp["variable"], str)

    testcase.assertEqual(set(resp["location"].keys()), {"lat", "lon"})
    testcase.assertIsInstance(resp["location"]["lat"], (int, float))
    testcase.assertNotIsInstance(resp["location"]["lat"], bool)
    testcase.assertIsInstance(resp["location"]["lon"], (int, float))
    testcase.assertNotIsInstance(resp["location"]["lon"], bool)

    testcase.assertIn(resp["state"], set(schema["properties"]["state"]["enum"]))
    testcase.assertIs(resp["advisory_only"], True)

    if resp["state"] == "ABSTAIN":
        testcase.assertIn("p_bust", resp)
        testcase.assertIsNone(resp["p_bust"])
        testcase.assertIs(resp["abstained"], True)
    else:
        testcase.assertIn("p_bust", resp)
        if resp["p_bust"] is not None:
            testcase.assertIsInstance(resp["p_bust"], (int, float))
            testcase.assertNotIsInstance(resp["p_bust"], bool)
            testcase.assertGreaterEqual(resp["p_bust"], 0.0)
            testcase.assertLessEqual(resp["p_bust"], 1.0)
        if resp["evidence"] and resp["evidence"][0].get("fixture_type") == "SYNTHETIC_REPLAY_ONLY":
            testcase.assertIsNone(resp["p_bust"])
        testcase.assertIs(resp["abstained"], False)

    testcase.assertIsInstance(resp["evidence"], list)
    testcase.assertTrue(all(isinstance(item, dict) for item in resp["evidence"]))
    testcase.assertIsInstance(resp["provenance"], list)
    testcase.assertTrue(all(isinstance(item, dict) for item in resp["provenance"]))
    testcase.assertIsInstance(resp["reason_codes"], list)
    testcase.assertTrue(all(isinstance(item, str) for item in resp["reason_codes"]))


class SyntheticReplayScoringTests(unittest.TestCase):
    def test_causality_and_demo(self):
        case = load_case(CASE_PATH)
        self.assertIsNone(case["verification"]["value"])
        result = score_case(case)
        self.assertEqual(result["state"], "CAUTION")
        self.assertTrue(result["advisory_only"])

    def test_trust_response(self):
        case = _make_case(
            features={
                "source_complete": True,
                "ood_score": 0.1,
                "ensemble_spread": 0.5,
                "model_disagreement": 0.4,
            }
        )
        result = score_case(case)
        self.assertEqual(result["state"], "TRUST")
        self.assertIsNone(result["p_bust"])
        self.assertFalse(result["abstained"])
        self.assertTrue(result["advisory_only"])
        self.assertEqual(result["reason_codes"], ["NO_ELEVATED_SIGNAL"])

    def test_high_ensemble_spread_causes_caution(self):
        case = _make_case(
            features={
                "source_complete": True,
                "ood_score": 0.1,
                "ensemble_spread": 1.5,
                "model_disagreement": 0.1,
            }
        )
        result = score_case(case)
        self.assertEqual(result["state"], "CAUTION")
        self.assertIsNone(result["p_bust"])
        self.assertFalse(result["abstained"])
        self.assertEqual(result["reason_codes"], ["ELEVATED_DISAGREEMENT"])

    def test_high_model_disagreement_causes_caution(self):
        case = _make_case(
            features={
                "source_complete": True,
                "ood_score": 0.1,
                "ensemble_spread": 0.2,
                "model_disagreement": 2.0,
            }
        )
        result = score_case(case)
        self.assertEqual(result["state"], "CAUTION")
        self.assertIsNone(result["p_bust"])
        self.assertFalse(result["abstained"])
        self.assertEqual(result["reason_codes"], ["ELEVATED_DISAGREEMENT"])

    def test_abstain_withholds_probability_and_out_of_domain(self):
        case = _make_case(features={"ood_score": 0.9})
        result = score_case(case)
        self.assertEqual(result["state"], "ABSTAIN")
        self.assertIsNone(result["p_bust"])
        self.assertTrue(result["abstained"])
        self.assertTrue(result["advisory_only"])
        self.assertEqual(result["reason_codes"], ["OUT_OF_SUPPORTED_SCOPE"])

    def test_incomplete_input_abstains_with_null_pbust(self):
        case = _make_case(features={"source_complete": False, "ood_score": 0.1})
        result = score_case(case)
        self.assertEqual(result["state"], "ABSTAIN")
        self.assertIsNone(result["p_bust"])
        self.assertTrue(result["abstained"])
        self.assertEqual(result["reason_codes"], ["INPUT_INCOMPLETE"])

    def test_verification_values_are_never_used_in_scoring(self):
        baseline = _make_case(
            features={
                "source_complete": True,
                "ood_score": 0.1,
                "ensemble_spread": 0.5,
                "model_disagreement": 0.5,
            }
        )
        mutated = copy.deepcopy(baseline)
        mutated["verification"] = {"value": 999.9, "available_after_issue_time": False}

        self.assertEqual(score_case(baseline), score_case(mutated))

    def test_response_conforms_to_schema_and_invariants(self):
        for features in (
            {
                "source_complete": True,
                "ood_score": 0.1,
                "ensemble_spread": 0.2,
                "model_disagreement": 0.2,
            },
            {
                "source_complete": True,
                "ood_score": 0.1,
                "ensemble_spread": 1.8,
                "model_disagreement": 2.1,
            },
            {
                "source_complete": False,
                "ood_score": 0.1,
                "ensemble_spread": 0.2,
                "model_disagreement": 0.2,
            },
        ):
            case = _make_case(features=features)
            resp = score_case(case)
            _assert_matches_response_schema(self, resp)


class CaseValidationTests(unittest.TestCase):
    def test_invalid_fixture_type_rejected(self):
        case = _make_case(fixture_type="REAL_REPLAY")
        with self.assertRaises(CaseValidationError):
            validate_case(case)

    def test_non_null_verification_rejected_at_t0(self):
        case = _make_case(verification={"value": 19.5})
        with self.assertRaises(CaseValidationError):
            validate_case(case)

    def test_missing_required_case_field_rejected(self):
        for field in (
            "case_id",
            "issue_time",
            "valid_time",
            "variable",
            "location",
            "features",
            "forecast",
        ):
            case = _make_case()
            del case[field]
            with self.assertRaises(CaseValidationError):
                validate_case(case)

    def test_invalid_location_rejected(self):
        for bad_loc in (
            "not-an-object",
            {"lat": 26.5},
            {"lon": 88.7},
            {"lat": "26.5", "lon": 88.7},
            {"lat": True, "lon": 88.7},
            {"lat": 95.0, "lon": 88.7},
            {"lat": 26.5, "lon": 181.0},
        ):
            case = _make_case(location=bad_loc)
            with self.assertRaises(CaseValidationError):
                validate_case(case)

    def test_invalid_timestamps_rejected(self):
        for bad_issue, bad_valid in (
            ("not-a-timestamp", "2026-01-11T00:00:00Z"),
            ("2026-01-10", "2026-01-11T00:00:00Z"),
            ("2026-01-10T00:00:00Z", "invalid"),
            ("2026-01-10T00:00:00", "2026-01-11T00:00:00Z"),
        ):
            case = _make_case(issue_time=bad_issue, valid_time=bad_valid)
            with self.assertRaises(CaseValidationError):
                validate_case(case)

    def test_valid_time_earlier_than_issue_time_rejected(self):
        case = _make_case(
            issue_time="2026-01-11T00:00:00Z",
            valid_time="2026-01-10T23:59:59Z",
        )
        with self.assertRaises(CaseValidationError):
            validate_case(case)


class ConfigTests(unittest.TestCase):
    def test_load_config_defaults_and_overrides(self):
        cfg = load_config({})
        self.assertEqual(cfg.port, 8000)
        self.assertEqual(cfg.feature_schema_version, "1.0")
        self.assertEqual(
            cfg.allowed_origins,
            ("http://localhost:3000", "http://127.0.0.1:3000"),
        )

        custom = load_config(
            {
                "CASTGUARD_PORT": "9010",
                "CASTGUARD_CASES_PATH": "custom/cases.json",
                "CASTGUARD_FEATURE_SCHEMA_VERSION": "2.0",
                "CASTGUARD_ALLOWED_ORIGIN": "http://localhost:5173",
            }
        )
        self.assertEqual(custom.port, 9010)
        self.assertEqual(custom.cases_path, Path("custom/cases.json"))
        self.assertEqual(custom.feature_schema_version, "2.0")
        self.assertEqual(custom.allowed_origins, ("http://localhost:5173",))


class HttpApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = {
            "demo-002-trust": _make_case(
                case_id="demo-002-trust",
                features={
                    "source_complete": True,
                    "ood_score": 0.1,
                    "ensemble_spread": 0.3,
                    "model_disagreement": 0.2,
                },
            ),
            "demo-001": _make_case(case_id="demo-001"),
            "demo-003-abstain": _make_case(
                case_id="demo-003-abstain",
                features={"source_complete": False, "ood_score": 0.1},
            ),
        }
        config = CastguardConfig(
            host="127.0.0.1",
            port=0,
            feature_schema_version="1.0",
            allowed_origins=("http://localhost:3000",),
        )
        cls.server = create_server(config=config, cases=cases)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def test_health_endpoint(self):
        status, _, payload = _http_request(f"{self.base_url}/api/v1/health")
        self.assertEqual(status, 200)
        self.assertEqual(
            payload,
            {
                "status": "ok",
                "mode": "synthetic_replay_only",
                "model_training": "NOT_AUTHORIZED",
                "live_ingestion": "NOT_AUTHORIZED",
            },
        )

    def test_case_listing_sorted(self):
        status, _, payload = _http_request(f"{self.base_url}/api/v1/cases")
        self.assertEqual(status, 200)
        self.assertEqual(
            payload,
            {"cases": ["demo-001", "demo-002-trust", "demo-003-abstain"]},
        )

    def test_score_trust_caution_and_abstain(self):
        status_trust, _, trust = _http_request(
            f"{self.base_url}/api/v1/reliability/score",
            method="POST",
            body=json.dumps(
                {
                    "case_id": "demo-002-trust",
                    "expected_feature_schema_version": "1.0",
                }
            ).encode("utf-8"),
        )
        self.assertEqual(status_trust, 200)
        _assert_matches_response_schema(self, trust)
        self.assertEqual(trust["state"], "TRUST")
        self.assertIsNone(trust["p_bust"])
        self.assertTrue(trust["advisory_only"])

        status_caution, _, caution = _http_request(
            f"{self.base_url}/api/v1/reliability/score",
            method="POST",
            body=json.dumps({"case_id": "demo-001"}).encode("utf-8"),
        )
        self.assertEqual(status_caution, 200)
        _assert_matches_response_schema(self, caution)
        self.assertEqual(caution["state"], "CAUTION")
        self.assertIsNone(caution["p_bust"])
        self.assertTrue(caution["advisory_only"])

        status_abstain, _, abstain = _http_request(
            f"{self.base_url}/api/v1/reliability/score",
            method="POST",
            body=json.dumps({"case_id": "demo-003-abstain"}).encode("utf-8"),
        )
        self.assertEqual(status_abstain, 200)
        _assert_matches_response_schema(self, abstain)
        self.assertEqual(abstain["state"], "ABSTAIN")
        self.assertIsNone(abstain["p_bust"])
        self.assertTrue(abstain["abstained"])
        self.assertTrue(abstain["advisory_only"])

    def test_unknown_case_id_returns_404(self):
        status, _, payload = _http_request(
            f"{self.base_url}/api/v1/reliability/score",
            method="POST",
            body=json.dumps({"case_id": "does-not-exist"}).encode("utf-8"),
        )
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"], "UNKNOWN_CASE_ID")
        self.assertIn("message", payload)

    def test_missing_or_empty_case_id_returns_400(self):
        for body in ({}, {"case_id": ""}, {"case_id": "   "}):
            status, _, payload = _http_request(
                f"{self.base_url}/api/v1/reliability/score",
                method="POST",
                body=json.dumps(body).encode("utf-8"),
            )
            self.assertEqual(status, 400)
            self.assertEqual(payload["error"], "CASE_ID_REQUIRED")
            self.assertIn("message", payload)

    def test_unexpected_request_fields_returns_400(self):
        status, _, payload = _http_request(
            f"{self.base_url}/api/v1/reliability/score",
            method="POST",
            body=json.dumps({"case_id": "demo-001", "extra": 123}).encode("utf-8"),
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"], "UNEXPECTED_REQUEST_FIELDS")
        self.assertIn("message", payload)

    def test_malformed_json_returns_400(self):
        status, _, payload = _http_request(
            f"{self.base_url}/api/v1/reliability/score",
            method="POST",
            body=b"{not-valid-json",
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"], "INVALID_JSON")
        self.assertIn("message", payload)

    def test_unsupported_feature_schema_version_returns_400(self):
        status, _, payload = _http_request(
            f"{self.base_url}/api/v1/reliability/score",
            method="POST",
            body=json.dumps(
                {
                    "case_id": "demo-001",
                    "expected_feature_schema_version": "9.9",
                }
            ).encode("utf-8"),
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"], "UNSUPPORTED_FEATURE_SCHEMA_VERSION")
        self.assertIn("message", payload)

    def test_cors_only_allows_configured_origin(self):
        status_ok, headers_ok, _ = _http_request(
            f"{self.base_url}/api/v1/health",
            headers={"Origin": "http://localhost:3000"},
        )
        self.assertEqual(status_ok, 200)
        self.assertEqual(
            headers_ok.get("Access-Control-Allow-Origin"),
            "http://localhost:3000",
        )

        status_blocked, headers_blocked, _ = _http_request(
            f"{self.base_url}/api/v1/health",
            headers={"Origin": "https://evil.example"},
        )
        self.assertEqual(status_blocked, 200)
        self.assertIsNone(headers_blocked.get("Access-Control-Allow-Origin"))

        status_null, headers_null, _ = _http_request(
            f"{self.base_url}/api/v1/health",
            headers={"Origin": "null"},
        )
        self.assertEqual(status_null, 200)
        self.assertIsNone(headers_null.get("Access-Control-Allow-Origin"))

    def test_invalid_feature_values_rejected(self):
        for bad_features in (
            {"source_complete": True, "ood_score": "bad"},
            {"source_complete": True, "ood_score": True},
            {"source_complete": True, "ood_score": float("nan")},
            {"source_complete": True, "ood_score": 0.1, "ensemble_spread": "high"},
        ):
            case = _make_case(features=bad_features)
            with self.assertRaises(CaseValidationError):
                score_case(case)

    def test_non_object_json_and_unknown_endpoint_error_shape(self):
        status_arr, _, payload_arr = _http_request(
            f"{self.base_url}/api/v1/reliability/score",
            method="POST",
            body=b"[]",
        )
        self.assertEqual(status_arr, 400)
        self.assertEqual(set(payload_arr.keys()), {"error", "message"})
        self.assertEqual(payload_arr["error"], "INVALID_REQUEST_BODY")

        status_404, _, payload_404 = _http_request(f"{self.base_url}/api/v1/does-not-exist")
        self.assertEqual(status_404, 404)
        self.assertEqual(set(payload_404.keys()), {"error", "message"})
        self.assertEqual(payload_404["error"], "NOT_FOUND")

    def test_no_stack_trace_leakage_on_internal_error(self):
        with mock.patch(
            "castguard.server.score_case",
            side_effect=RuntimeError("SENSITIVE_INTERNAL_TRACE_SECRET"),
        ):
            status, _, payload = _http_request(
                f"{self.base_url}/api/v1/reliability/score",
                method="POST",
                body=json.dumps({"case_id": "demo-001"}).encode("utf-8"),
            )
        self.assertEqual(status, 500)
        self.assertEqual(
            payload,
            {"error": "INTERNAL_ERROR", "message": "An internal error occurred."},
        )
        serialized = json.dumps(payload)
        self.assertNotIn("Traceback", serialized)
        self.assertNotIn("RuntimeError", serialized)
        self.assertNotIn("SENSITIVE_INTERNAL_TRACE_SECRET", serialized)

    def test_no_secret_or_payload_leakage_in_http_logs(self):
        def _matching_records(records: list[logging.LogRecord]) -> list[dict]:
            matches: list[dict] = []
            for rec in records:
                try:
                    entry = json.loads(rec.getMessage())
                except json.JSONDecodeError:
                    continue
                if (
                    entry.get("method") == "POST"
                    and entry.get("path") == "/api/v1/reliability/score"
                    and entry.get("status_code") == 200
                ):
                    matches.append(entry)
            return matches

        with self.assertLogs("castguard.http", level=logging.INFO) as captured:
            status, _, _ = _http_request(
                f"{self.base_url}/api/v1/reliability/score",
                method="POST",
                body=json.dumps({"case_id": "demo-001"}).encode("utf-8"),
                headers={"Authorization": "Bearer super-secret-token-12345"},
            )
            deadline = time.monotonic() + 2.0
            matching = _matching_records(captured.records)
            while not matching and time.monotonic() < deadline:
                time.sleep(0.01)
                matching = _matching_records(captured.records)
        self.assertEqual(status, 200)
        self.assertEqual(len(matching), 1)
        log_entry = matching[0]
        self.assertEqual(set(log_entry.keys()), {"method", "path", "status_code", "duration_ms"})
        self.assertEqual(log_entry["method"], "POST")
        self.assertEqual(log_entry["path"], "/api/v1/reliability/score")
        self.assertEqual(log_entry["status_code"], 200)
        raw_logs = "\n".join(captured.output)
        self.assertNotIn("super-secret-token-12345", raw_logs)
        self.assertNotIn("Authorization", raw_logs)
        self.assertNotIn("ensemble_spread", raw_logs)


if __name__ == "__main__":
    unittest.main()
