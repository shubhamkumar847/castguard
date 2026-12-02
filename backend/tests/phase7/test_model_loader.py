"""Phase 7.5 — TrustedModelLoader lifecycle, SHA-256 invalidation & production isolation tests."""

from __future__ import annotations

import shutil
from pathlib import Path

from backend.runtime.inference.model_loader import MODEL_LOADER_VERSION, TrustedModelLoader

SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")


def test_model_loader_caches_verified_bundle_and_invalidates_on_tampering(tmp_path: Path) -> None:
    copy_dir = tmp_path / "bundle"
    shutil.copytree(SYNTH_BUNDLE_DIR, copy_dir)

    loader = TrustedModelLoader(
        copy_dir, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
    )
    out1, compat1 = loader.load_verified()
    assert out1.valid is True and compat1.compatible is True

    # Cache hit reuses verified outcome smoothly
    out2, compat2 = loader.load_verified()
    assert out2 is out1 and compat2 is compat1

    # Tampering manifest triggers clean invalidation & checksum rejection
    manifest_file = copy_dir / "bundle_manifest.json"
    manifest_file.write_text('{"bundle_id": "corrupt"}', encoding="utf-8")
    out3, compat3 = loader.load_verified()
    assert out3.valid is False and compat3.compatible is False
    assert "ARTIFACT_CHECKSUM_MISMATCH" in out3.reason_codes


def test_model_loader_rejects_synthetic_in_prod_and_missing_dir(tmp_path: Path) -> None:
    prod_loader = TrustedModelLoader(SYNTH_BUNDLE_DIR, runtime_mode="production")
    out_p, compat_p = prod_loader.load_verified()
    assert out_p.valid is False and compat_p.compatible is False
    assert "ARTIFACT_SYNTHETIC_IN_PROD" in out_p.reason_codes

    tele = prod_loader.readiness_metadata()
    assert tele["loader_version"] == MODEL_LOADER_VERSION
    assert tele["model_available"] is False
    assert "ARTIFACT_SYNTHETIC_IN_PROD" in tele["status_reasons"]

    # Missing path returns ARTIFACT_MISSING without filesystem path leakage
    miss_loader = TrustedModelLoader(tmp_path / "nonexistent_dir", runtime_mode="production")
    out_m, _ = miss_loader.load_verified()
    assert out_m.valid is False
    assert "ARTIFACT_MISSING" in out_m.reason_codes
    assert str(tmp_path) not in " ".join(out_m.mismatch_details)
