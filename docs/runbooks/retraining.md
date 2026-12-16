# Weekly retraining

`train-volatility` retrains E1/E2 candidates, compares the winner with the
champion, and records the gate decision. The deployment runs every Sunday at
02:00 UTC (`0 2 * * 0`) with concurrency 1.

## Manual trigger

```powershell
prefect deployment run "train-volatility/train-volatility"
```

For a local run with a frozen snapshot:

```powershell
$env:BMIP_AS_OF = "2026-12-12T00:30:00Z"
$env:MLFLOW_TRACKING_URI = "http://127.0.0.1:5000"
python scripts/w2a_train.py --feature-source snapshot --infer
```

With Feast historical features:

```powershell
python scripts/w2a_train.py --feature-source feast --infer
```

The run writes `evidence/ml/train-weekly_<timestamp>.json`. The batch metrics
are pushed to `job="train"`, including `bmip_last_success_timestamp_seconds`.

## Alert: BmipTrainingStale

The alert fires when `job="train"` has no successful timestamp for more than
eight days.

1. Check the last deployment run and its logs in Prefect.
2. Check that a Prefect worker is polling the `local-process` work pool.
3. Check MLflow for the last training run and the `champion` alias.
4. Run the manual trigger after the cause is fixed.
5. Confirm `evidence/ml/train-weekly_*.json` has `gate_pass`, `registry`, and
   per-symbol metrics.

If the gate rejects the challenger, keep the current champion, record the
decision, and report the blocker. Do not promote a model just to clear the
alert.
