"""CASTGUARD Phase 5.8 — Calibration Review, Reliability Diagram & CSV/JSON Exports."""

from __future__ import annotations

import csv
import hashlib
import json
import struct
import zlib
from pathlib import Path

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from backend.model_training.splitting import Phase5SampleRecord
from backend.pipelines.calibration import ReliabilityDiagramBin, compute_ece_and_bins
from backend.pipelines.contracts import ContractValidationError

CALIBRATION_REVIEW_VERSION = "5.8_calibration_review_v1"


class CalibrationReviewReport(BaseModel):
    """Structured before-vs-after calibration diagnostics and artifact paths."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    review_version: str = CALIBRATION_REVIEW_VERSION
    is_synthetic_non_production: bool
    n_bins: int
    sparse_bin_threshold: int
    valid_sample_count: int
    missing_excluded_count: int
    uncalibrated_ece: float
    uncalibrated_mce: float
    uncalibrated_brier: float
    calibrated_ece: float
    calibrated_mce: float
    calibrated_brier: float
    calibrated_sparse_bins: list[int]
    calibrated_empty_bins: list[int]
    bins_csv_path: str | None = None
    metrics_json_path: str | None = None
    diagram_png_path: str | None = None
    bins_csv_sha256: str | None = None
    metrics_json_sha256: str | None = None
    diagram_png_sha256: str | None = None
    review_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def _draw_line(
    canvas: np.ndarray,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    color: tuple[int, int, int],
    thickness: int = 1,
) -> None:
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    h, w, _ = canvas.shape
    for i in range(steps + 1):
        t = i / steps
        x = int(round(x0 + t * (x1 - x0)))
        y = int(round(y0 + t * (y1 - y0)))
        for dx in range(-thickness, thickness + 1):
            for dy in range(-thickness, thickness + 1):
                px, py = x + dx, y + dy
                if 0 <= px < w and 0 <= py < h:
                    canvas[py, px] = color


def _draw_circle(
    canvas: np.ndarray,
    cx: int,
    cy: int,
    radius: int,
    color: tuple[int, int, int],
) -> None:
    h, w, _ = canvas.shape
    for dx in range(-radius, radius + 1):
        for dy in range(-radius, radius + 1):
            if dx * dx + dy * dy <= radius * radius:
                px, py = cx + dx, cy + dy
                if 0 <= px < w and 0 <= py < h:
                    canvas[py, px] = color


def render_reliability_diagram_png(
    *,
    output_path: Path,
    uncal_bins: list[ReliabilityDiagramBin],
    cal_bins: list[ReliabilityDiagramBin],
) -> str:
    """Render deterministic pure-Python RGB PNG reliability diagram without matplotlib."""
    width, height = 640, 480
    pad_l, pad_r, pad_t, pad_b = 64, 32, 32, 56
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    canvas = np.full((height, width, 3), 255, dtype=np.uint8)

    # Light gridlines & axes
    for frac in (0.2, 0.4, 0.6, 0.8, 1.0):
        gx = int(round(pad_l + frac * plot_w))
        gy = int(round(pad_t + (1.0 - frac) * plot_h))
        _draw_line(canvas, gx, pad_t, gx, pad_t + plot_h, (226, 232, 240), thickness=0)
        _draw_line(canvas, pad_l, gy, pad_l + plot_w, gy, (226, 232, 240), thickness=0)

    # Plot border
    _draw_line(canvas, pad_l, pad_t, pad_l + plot_w, pad_t, (51, 65, 85), thickness=0)
    _draw_line(canvas, pad_l, pad_t + plot_h, pad_l + plot_w, pad_t + plot_h, (51, 65, 85), thickness=0)
    _draw_line(canvas, pad_l, pad_t, pad_l, pad_t + plot_h, (51, 65, 85), thickness=0)
    _draw_line(canvas, pad_l + plot_w, pad_t, pad_l + plot_w, pad_t + plot_h, (51, 65, 85), thickness=0)

    # Perfect calibration diagonal (y = x) in muted slate
    _draw_line(canvas, pad_l, pad_t + plot_h, pad_l + plot_w, pad_t, (148, 163, 184), thickness=1)

    def _to_px(x_val: float, y_val: float) -> tuple[int, int]:
        px = int(round(pad_l + np.clip(x_val, 0.0, 1.0) * plot_w))
        py = int(round(pad_t + (1.0 - np.clip(y_val, 0.0, 1.0)) * plot_h))
        return px, py

    for bins, color in (
        (uncal_bins, (217, 119, 6)),   # Amber for uncalibrated raw scores
        (cal_bins, (13, 148, 136)),    # Teal for calibrated probabilities
    ):
        pts = [
            _to_px(b.mean_predicted_prob, b.fraction_of_positives)
            for b in bins
            if b.count > 0 and b.mean_predicted_prob is not None and b.fraction_of_positives is not None
        ]
        for p0, p1 in zip(pts, pts[1:]):
            _draw_line(canvas, p0[0], p0[1], p1[0], p1[1], color, thickness=1)
        for pt in pts:
            _draw_circle(canvas, pt[0], pt[1], 4, color)

    raw_rows = b"".join(b"\x00" + canvas[y].tobytes() for y in range(height))
    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(raw_rows, level=6))
        + _png_chunk(b"IEND", b"")
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(png_bytes)
    return hashlib.sha256(png_bytes).hexdigest()


def generate_calibration_review(
    *,
    records: list[Phase5SampleRecord],
    uncalibrated_probs: np.ndarray | list[float],
    calibrated_probs: np.ndarray | list[float],
    is_synthetic_non_production: bool = True,
    n_bins: int = 10,
    sparse_bin_threshold: int = 10,
    output_dir: Path | None = None,
) -> CalibrationReviewReport:
    """Compute binned calibration diagnostics before/after calibration & export CSV, JSON, PNG."""
    u_arr = np.asarray(uncalibrated_probs, dtype=np.float64)
    c_arr = np.asarray(calibrated_probs, dtype=np.float64)
    if len(u_arr) != len(records) or len(c_arr) != len(records):
        raise ContractValidationError("CALIBRATION_REVIEW_LENGTH_MISMATCH")

    valid_idx = [i for i, r in enumerate(records) if r.y_bust is not None]
    if not valid_idx:
        raise ContractValidationError("ZERO_VALID_LABELS_FOR_CALIBRATION_REVIEW")

    y_true = np.array([int(records[i].y_bust) for i in valid_idx if records[i].y_bust is not None], dtype=np.int32)
    u_valid = u_arr[valid_idx]
    c_valid = c_arr[valid_idx]

    u_ece, u_mce, u_bins = compute_ece_and_bins(y_true, u_valid, n_bins=n_bins)
    c_ece, c_mce, c_bins = compute_ece_and_bins(y_true, c_valid, n_bins=n_bins)

    y_np = y_true.astype(np.float64)
    u_brier = float(np.mean((u_valid - y_np) ** 2))
    c_brier = float(np.mean((c_valid - y_np) ** 2))

    cal_sparse = [b.bin_index for b in c_bins if 0 < b.count < sparse_bin_threshold]
    cal_empty = [b.bin_index for b in c_bins if b.count == 0]

    csv_path_str: str | None = None
    json_path_str: str | None = None
    png_path_str: str | None = None
    csv_sha: str | None = None
    json_sha: str | None = None
    png_sha: str | None = None

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        csv_path = output_dir / "calibration_bins.csv"
        with csv_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(
                [
                    "curve_type",
                    "bin_index",
                    "lower",
                    "upper",
                    "count",
                    "mean_pred",
                    "empirical_freq",
                    "gap",
                    "is_sparse",
                    "is_empty",
                ]
            )
            for curve_name, bins in (("uncalibrated", u_bins), ("calibrated", c_bins)):
                for b in bins:
                    gap = (
                        ""
                        if (b.mean_predicted_prob is None or b.fraction_of_positives is None)
                        else round(abs(b.fraction_of_positives - b.mean_predicted_prob), 6)
                    )
                    writer.writerow(
                        [
                            curve_name,
                            b.bin_index,
                            b.bin_lower,
                            b.bin_upper,
                            b.count,
                            "" if b.mean_predicted_prob is None else round(b.mean_predicted_prob, 6),
                            "" if b.fraction_of_positives is None else round(b.fraction_of_positives, 6),
                            gap,
                            str(0 < b.count < sparse_bin_threshold),
                            str(b.count == 0),
                        ]
                    )
        csv_sha = hashlib.sha256(csv_path.read_bytes()).hexdigest()
        csv_path_str = str(csv_path)

        png_path = output_dir / "reliability_diagram.png"
        png_sha = render_reliability_diagram_png(output_path=png_path, uncal_bins=u_bins, cal_bins=c_bins)
        png_path_str = str(png_path)

        metrics_payload = {
            "review_version": CALIBRATION_REVIEW_VERSION,
            "is_synthetic_non_production": is_synthetic_non_production,
            "n_bins": n_bins,
            "sparse_bin_threshold": sparse_bin_threshold,
            "valid_sample_count": len(valid_idx),
            "missing_excluded_count": len(records) - len(valid_idx),
            "uncalibrated": {"ece": u_ece, "mce": u_mce, "brier_score": u_brier},
            "calibrated": {"ece": c_ece, "mce": c_mce, "brier_score": c_brier},
            "calibrated_sparse_bins": cal_sparse,
            "calibrated_empty_bins": cal_empty,
            "bins_csv_sha256": csv_sha,
            "diagram_png_sha256": png_sha,
        }
        json_path = output_dir / "calibration_metrics.json"
        json_bytes = json.dumps(metrics_payload, indent=2).encode("utf-8")
        json_path.write_bytes(json_bytes)
        json_sha = hashlib.sha256(json_bytes).hexdigest()
        json_path_str = str(json_path)

    payload = {
        "review_version": CALIBRATION_REVIEW_VERSION,
        "is_synthetic_non_production": is_synthetic_non_production,
        "n_bins": n_bins,
        "sparse_bin_threshold": sparse_bin_threshold,
        "valid_sample_count": len(valid_idx),
        "missing_excluded_count": len(records) - len(valid_idx),
        "uncalibrated_ece": u_ece,
        "uncalibrated_mce": u_mce,
        "uncalibrated_brier": u_brier,
        "calibrated_ece": c_ece,
        "calibrated_mce": c_mce,
        "calibrated_brier": c_brier,
        "calibrated_sparse_bins": cal_sparse,
        "calibrated_empty_bins": cal_empty,
        "bins_csv_path": csv_path_str,
        "metrics_json_path": json_path_str,
        "diagram_png_path": png_path_str,
        "bins_csv_sha256": csv_sha,
        "metrics_json_sha256": json_sha,
        "diagram_png_sha256": png_sha,
    }
    sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return CalibrationReviewReport(**payload, review_sha256=sha)
