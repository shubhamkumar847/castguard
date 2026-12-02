"""Explicitly flagged synthetic fixture helpers for Phase 5 offline software testing.

IMPORTANT: All data produced here is purely synthetic (`is_synthetic_non_production=True`),
NOT scientific IMD observations or owner-approved C4 targets.
"""

from __future__ import annotations

import datetime as dt
import math

from backend.model_training.splitting import Phase5SampleRecord, SplitPolicyConfig
from backend.phase4_features.part2_pipeline import Part2FeatureRequest, Phase4Part2Pipeline


def make_synthetic_samples(
    n_days: int = 80,
    cells_per_day: int = 3,
    day_step: int = 1,
    seed_offset: int = 0,
    include_missing_labels: bool = False,
    force_y_value: int | None = None,
) -> list[Phase5SampleRecord]:
    """Generate deterministic Phase 4 Part 2 feature vectors + synthetic binary labels."""
    pipeline = Phase4Part2Pipeline()
    start = dt.datetime(2015, 6, 1, 0, 0, tzinfo=dt.timezone.utc)
    samples: list[Phase5SampleRecord] = []

    for d_idx in range(n_days):
        issue_dt = start + dt.timedelta(days=d_idx * day_step)
        lead_day = ((d_idx + seed_offset) % 9) + 1
        event_id = f"SYNTH_{issue_dt.strftime('%Y%m%d%H')}_L{lead_day}"
        group_id = issue_dt.date().isoformat()

        for c_idx in range(cells_per_day):
            cell_index = 1000 + c_idx
            # Construct deterministic ensemble members with varying spread & magnitude
            phase_val = math.sin((d_idx * 0.37) + (c_idx * 0.91) + seed_offset)
            high_spread = ((d_idx + c_idx + seed_offset) % 3) == 0
            base_mm = 12.0 + 18.0 * max(0.0, phase_val)
            spread_scale = 14.0 if high_spread else 2.0
            members = {
                "c00": round(base_mm, 3),
                "p01": round(max(0.0, base_mm - spread_scale * 0.8), 3),
                "p02": round(max(0.0, base_mm + spread_scale * 0.9), 3),
                "p03": round(max(0.0, base_mm - spread_scale * 0.4), 3),
                "p04": round(max(0.0, base_mm + spread_scale * 1.2), 3),
            }
            req = Part2FeatureRequest(
                event_id=event_id,
                cell_index=cell_index,
                lat=20.0 + 0.25 * c_idx,
                lon=78.0 + 0.25 * c_idx,
                issue_time_utc=issue_dt,
                lead_day=lead_day,
                feature_available_utc=issue_dt,
                member_precip_mm=members,
            )
            out = pipeline.compute_features(req)

            if include_missing_labels and (d_idx % 7 == 0 and c_idx == 0):
                y_bust = None
                excl = "SYNTHETIC_MISSING_OBS"
            elif force_y_value is not None:
                y_bust = force_y_value
                excl = None
            else:
                # Synthetic signal correlated with spread and lead_day
                score = (1.0 if high_spread else -0.6) + 0.08 * lead_day + 0.3 * phase_val
                y_bust = 1 if score > 0.65 else 0
                excl = None

            samples.append(
                Phase5SampleRecord(
                    event_id=event_id,
                    cell_index=cell_index,
                    issue_time_utc=issue_dt,
                    lead_day=lead_day,
                    event_group_id=group_id,
                    features_ordered=out.features_ordered,
                    y_bust=y_bust,
                    exclusion_reason=excl,
                )
            )
    return samples


def synthetic_split_policy() -> SplitPolicyConfig:
    """Return explicitly flagged synthetic non-production SplitPolicyConfig."""
    return SplitPolicyConfig(
        policy_status="PROPOSED",
        is_synthetic_non_production=True,
        c4_approved_by_owner=False,
        c5_approved_by_owner=False,
    )
