# CASTGUARD Model Specification

## Scope freeze required before training
The model is not allowed to train until the team records: one geographic scope, one forecast product/version, one variable, one statistic, one verification source, one error metric, and one sourced threshold.

## Target
For an issue-time forecast `F(t0)` and later verification `Y`, define an error event:

`BUST = 1[error(F(t0), Y) > threshold(variable, statistic, scope)]`

`P(BUST)` is the calibrated probability of that event. The threshold is not invented by this package; it must be approved and sourced before training.

## Recommended baseline ladder
1. Climatology or historical event rate.
2. Forecast-error persistence / recent skill baseline.
3. Logistic regression or calibrated tree using issue-time features.
4. Reliability model with ensemble evidence, model disagreement, revisions, regime distance, missingness and provenance.

The complex model must beat or justify itself against the baselines on a chronological untouched test set. If it does not, keep the baseline and report the result honestly.

## Calibration and abstention
Evaluate reliability diagrams, Brier score, log loss, calibration error, discrimination, coverage, abstention rate, and review burden only after a permitted dataset exists. ABSTAIN is a valid output and must not be counted as a false probability.

## Leakage controls
- Seal all features at issue time `t0`.
- Keep later verification only for labels and post-hoc evaluation.
- Split chronologically; add event-held-out testing where relevant.
- Record source availability timestamps and feature version.
