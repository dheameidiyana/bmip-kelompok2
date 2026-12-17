# Model promotion

The promotion gate compares a challenger with the current champion on the last
seven labelled test days.

- MAE must improve by at least 5%.
- RMSE must not worsen by more than 5%.
- Leakage and model-card checks must pass.

If the gate passes, the candidate receives the `champion` alias, the previous
champion receives `archived`, and `serving.model_decisions` records the
promotion. If the gate fails, the challenger remains registered but the champion
does not change.

Use `python scripts/c3b_promotion_check.py` to verify the decision logic without
changing MLflow. A real promotion must still be checked through MLflow aliases
and `serving.model_metrics`.

## Live verification (C4)

`bmip.ml.registry.apply_promotion` applies a promotion plan to live MLflow
aliases (`challenger`, `archived`, `champion`) and mirrors the result to
`serving.model_metrics`, `serving.model_decisions`, and the model card artifact.
`scripts/w2a_train.py` uses this function for every registered candidate.

Start MLflow, then run the live check:

```powershell
docker compose --env-file .env --profile n1 --profile n2 `
  -f deploy/compose.base.yml -f deploy/compose.dev.yml -f deploy/compose.ml.yml `
  up -d postgres-ml mlflow-db-init mlflow
python scripts/c4_promotion_live.py
```

The script records `evidence/ml/promotion-live_<stamp>.json` and checks:

1. A normal retrain against the current champion is rejected when the gate
   fails: `challenger` points to the new version, `champion` and `archived`
   stay unchanged, and the decision is `rejected`.
2. If step 1 was rejected, a bootstrap retrain (`--ignore-champion`, gate vs
   persistence baseline, as in C1 evidence) promotes a new version through the
   same live path: `champion` changes, the old champion becomes `archived`, and
   the decision is `promoted`.
3. A fresh API process returns `/v1/model/latest` with the MLflow champion
   version and `/v1/predict` with `status=ok` for that version.

`--ignore-champion` is for bootstrap/rehearsal only; the weekly Prefect flow
runs without it so retraining compares against the incumbent champion.

## Clean clone registry bootstrap

A clean clone with fresh volumes has an empty MLflow registry. After replay,
backfill, gold, and serving are ready, bootstrap the registry by retraining
from the rebuilt gold table:

```powershell
$env:LAKE_READER = "pyiceberg"
$env:BMIP_AS_OF = "2026-12-12T00:30:00Z"
python scripts/w2a_train.py --feature-source gold --infer
```

This registers version 1, sets `champion`, fills `serving.model_metrics` and
`serving.model_decisions`, and writes batch predictions for all configured
symbols. Without an incumbent champion, the first gate compares the candidate
with the persistence baseline. Verify with:

```powershell
python scripts/c4_promotion_live.py --api-key $env:BMIP_API_KEY
```

If a frozen snapshot is available instead of full gold history, pass
`--feature-source snapshot` (requires the snapshot parquet under
`data/ml/snapshots/` matching the latest `evidence/ml/dataset_*.json`).
