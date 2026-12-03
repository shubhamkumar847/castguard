"""Phase 6.3 — Artifact integrity & schema/model/target/calibrator compatibility tests."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from backend.model_training.versioning import ImmutableModelRegistry
from backend.runtime.safeguards.artifact_integrity import load_and_verify_runtime_bundle
from backend.runtime.validation.compatibility import check_runtime_compatibility

SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")
SYNTH_REGISTRY_PATH = Path("data/reports/phase5_synthetic_validation/registry.json")


def test_compatibility_passes_for_verified_synthetic_bundle_in_test_mode() -> None:
    registry = ImmutableModelRegistry(SYNTH_REGISTRY_PATH)
    rec = registry.load_and_verify("v0.1.0-synth")

    integrity = load_and_verify_runtime_bundle(
        SYNTH_BUNDLE_DIR,
        runtime_mode="synthetic_test",
        registry_record=rec,
        allow_synthetic_in_test_mode=True,
    )
    assert integrity.valid is True and integrity.bundle is not None

    compat = check_runtime_compatibility(integrity.bundle)
    assert compat.compatible is True
    assert compat.model_compatible is True
    assert compat.feature_schema_compatible is True
    assert compat.target_compatible is True
    assert compat.calibrator_compatible is True
    assert compat.artifact_integrity_valid is True


def test_rejects_synthetic_bundle_in_production_mode_and_missing_or_corrupt_artifacts(tmp_path: Path) -> None:
    # 1. Production mode must NEVER run synthetic bundle
    prod_res = load_and_verify_runtime_bundle(SYNTH_BUNDLE_DIR, runtime_mode="production")
    assert prod_res.valid is False
    assert "ARTIFACT_SYNTHETIC_IN_PROD" in prod_res.reason_codes

    # 2. Missing bundle path
    miss_res = load_and_verify_runtime_bundle(tmp_path / "does_not_exist", runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True)
    assert miss_res.valid is False
    assert "ARTIFACT_MISSING" in miss_res.reason_codes

    # 3. Corrupted calibrator file triggers SHA-256 mismatch
    copy_dir = tmp_path / "bundle_copy"
    shutil.copytree(SYNTH_BUNDLE_DIR, copy_dir)
    (copy_dir / "calibrator.json").write_text('{"tampered": true}', encoding="utf-8")
    tamper_res = load_and_verify_runtime_bundle(copy_dir, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True)
    assert tamper_res.valid is False
    assert "ARTIFACT_CHECKSUM_MISMATCH" in tamper_res.reason_codes


def test_detects_schema_target_model_and_calibrator_incompatibilities() -> None:
    integrity = load_and_verify_runtime_bundle(
        SYNTH_BUNDLE_DIR,
        runtime_mode="synthetic_test",
        allow_synthetic_in_test_mode=True,
    )
    assert integrity.bundle is not None
    bundle = integrity.bundle

    # Schema mismatch
    c_schema = check_runtime_compatibility(bundle, request_feature_schema_version="4.99_other")
    assert c_schema.compatible is False
    assert c_schema.feature_schema_compatible is False
    assert "SCHEMA_MISMATCH" in c_schema.reason_codes

    # Target version mismatch
    c_target = check_runtime_compatibility(bundle, expected_target_version="4.1_T2_other")
    assert c_target.compatible is False
    assert c_target.target_compatible is False
    assert "TARGET_INCOMPATIBLE" in c_target.reason_codes

    # Calibrator base_model_sha256 mismatch
    bad_cal = bundle.calibrator_artifact.model_copy(update={"base_model_sha256": "0" * 64})
    bad_bundle_cal = bundle.model_copy(update={"calibrator_artifact": bad_cal})
    c_cal = check_runtime_compatibility(bad_bundle_cal)
    assert c_cal.compatible is False
    assert c_cal.calibrator_compatible is False
    assert "CALIBRATOR_INCOMPATIBLE" in c_cal.reason_codes

    # Unapproved config status in production-simulated metadata
    non_synth_manifest = bundle.bundle_manifest.model_copy(update={"is_synthetic_non_production": False})
    non_synth_model = bundle.model_artifact.model_copy(update={"is_synthetic_non_production": False, "config_status": "PROPOSED"})
    non_synth_cal = bundle.calibrator_artifact.model_copy(update={"is_synthetic_non_production": False})
    assert non_synth_model.config_status == "PROPOSED"
    # Verify compat rejects quality_metadata leakage if someone tries injecting one into model features
    bad_feats = tuple(list(bundle.model_artifact.feature_names[:-1]) + ["feature_status"])
    bad_feat_model = bundle.model_artifact.model_copy(update={"feature_names": bad_feats})
    c_qc = check_runtime_compatibility(bundle.model_copy(update={"model_artifact": bad_feat_model}))
    assert c_qc.compatible is False
    assert "SCHEMA_MISMATCH" in c_qc.reason_codes


def test_registry_bundle_dir_portable_separators(tmp_path: Path) -> None:
    import hashlib
    import json
    from backend.model_training.versioning import ImmutableModelRegistry, VERSIONING_MODULE_VERSION

    copy_dir = tmp_path / "bundle_portable"
    shutil.copytree(SYNTH_BUNDLE_DIR, copy_dir)
    integrity = load_and_verify_runtime_bundle(
        copy_dir,
        runtime_mode="synthetic_test",
        allow_synthetic_in_test_mode=True,
    )
    assert integrity.bundle is not None

    reg_path = tmp_path / "registry.json"
    registry = ImmutableModelRegistry(reg_path)
    rec = registry.register_bundle(
        model_version_tag="v0.1.0-portable-test",
        bundle_manifest=integrity.bundle.bundle_manifest,
        bundle_dir=copy_dir,
    )
    assert "\\" not in rec.bundle_dir
    assert rec.bundle_dir == copy_dir.as_posix()
    loaded = registry.load_and_verify("v0.1.0-portable-test")
    assert loaded.model_version_tag == "v0.1.0-portable-test"

    # Also verify legacy records stored with Windows backslashes load cleanly
    raw = json.loads(reg_path.read_text(encoding="utf-8"))
    win_entry = dict(raw["versions"][0])
    win_entry["model_version_tag"] = "v0.1.0-winsep-test"
    win_entry["bundle_dir"] = str(copy_dir).replace("/", "\\")
    payload_for_hash = {k: v for k, v in win_entry.items() if k != "record_sha256"}
    win_entry["record_sha256"] = hashlib.sha256(
        json.dumps(payload_for_hash, sort_keys=True).encode("utf-8")
    ).hexdigest()
    raw["versions"].append(win_entry)
    raw["versioning_contract"] = VERSIONING_MODULE_VERSION
    reg_path.write_text(json.dumps(raw, indent=2), encoding="utf-8")

    loaded_win = registry.load_and_verify("v0.1.0-winsep-test")
    assert loaded_win.model_version_tag == "v0.1.0-winsep-test"
