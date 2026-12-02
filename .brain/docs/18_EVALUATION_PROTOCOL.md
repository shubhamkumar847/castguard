# 18. Evaluation Protocol

This protocol makes the model auditable without inventing results.

## Required report fields
- Scope and forecast product/version
- Variable, statistic, error metric and sourced threshold
- Date range and number of cases
- Train/calibration/test/event-holdout split rule
- Baselines and model versions
- Calibration and discrimination metrics
- Abstention coverage and review burden
- Missing-data and OOD behaviour
- Confidence intervals or uncertainty method
- Known limitations and reproducibility commands

## Release rule
No metric may be shown in the deck or demo until it is linked to a stored dataset snapshot, code revision, command, output artifact, reviewer, and limitation note.

## Current status
`TODO`: no empirical CASTGUARD performance result is claimed by this package.
