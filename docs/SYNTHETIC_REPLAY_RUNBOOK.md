# Synthetic Replay Runbook

This runs the interface and safety prototype only; it does not measure skill or authorize live ingestion/model training.

```bash
PYTHONPATH=backend python3 scripts/run_replay.py
python3 scripts/check_causality.py
python3 -m unittest discover -s tests -p '*unittest.py'
```

API: `PYTHONPATH=backend python3 -m castguard`, then POST `{"case_id":"demo-001"}` to `/api/v1/reliability/score`.
