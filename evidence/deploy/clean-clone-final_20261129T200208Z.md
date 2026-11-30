id        : T-25
timestamp : 2026-11-29T20:02:08Z
commit    : d7efe7a
command   : git clone; python -m venv .venv; pip install -e ".[dev,ml,dashboard]"; gen_env/gen_certs/gen_htpasswd; COMPOSE_PROJECT_NAME=bmip-t25-c3d docker compose -f base -f dev -f ml up -d --build; bootstrap minio+lakekeeper; e2e-smoke; 2h replay; stream/gold/serving; c3a_roles; doctor; quality; screenshots
result    : PASS (with documented deviations)
owner     : lois

## Clean clone

- Clone: `C:\Users\Asus\AppData\Local\Temp\opencode\bmip-c3d-final`
- Source: local repository `E:\SMT 5\Desain Aplikasi Big Data\0.Projek\bmip-kelompok2`
- Branch: `slot/c3-d-lois`
- HEAD: `d7efe7a`
- `git status --short`: clean after clone
- Python: 3.11.8
- Isolated compose project: `COMPOSE_PROJECT_NAME=bmip-t25-c3d` (fresh volumes)
- `.env`, certs, and htpasswd were generated in the clone; nothing was copied from the developer worktree

## Deviations

1. GNU Make is not installed on this machine (`make.ps1` throws
   `GNU Make not found`). The Make targets were executed as their equivalent
   Python and Docker Compose commands instead of `make`.
2. The clean clone needed `deploy/compose.ml.yml` in addition to
   `compose.base.yml` + `compose.dev.yml`. Without the ML overlay, `api` waits
   for `mlflow:5000` and stays unhealthy. `docs/install.md` says host MLflow is
   optional, but the current API readiness path requires a reachable MLflow.
3. `minio-init` and `lakekeeper-bootstrap` were both run manually with profiles
   `n1..n4`. `make bootstrap` currently runs only `minio-init`; on a fresh
   volume that leaves the Lakekeeper namespaces absent and `lake=false`.
4. `c3a_roles.py` was run after `gold` + `serving`, because the read-only role
   grant needs the `serving` schema. `api-2` was unhealthy until the grants
   existed and the replica was recreated.
5. The first `stream --once` invocation exceeded the 30-minute shell timeout
   after committing 137,000 events. A second `--once` run resumed the remaining
   31,156 events; final consumer lag was 0.
6. Documentation was checked on `http://127.0.0.1:8089/`; the separate
   `https://docs.bmip.local` Traefik route was already evidenced in C3-D.

## Runtime evidence

- `doctor --evidence`: PASS for traefik, redpanda, postgres-core, minio,
  lakekeeper, api, api-2, compose/ps, all HTTP checks, S3 buckets, Lakekeeper
  namespaces, ops tables, and Lakekeeper DB.
  - Evidence: `evidence/deploy/clean-clone-final-health_20261129T200208Z.md`
- `/health/ready`: `200`
  `{"status":"ready","checks":{"lake":true,"serving":true}}`
- `e2e-smoke`: PASS (health, replay, bronze counts, ledger checksums).
  - Evidence: `evidence/e2e/SMOKE-T25-final_20261129T200208Z.txt`
- Replay window: 168,153 rows from Binance Vision
  `2026-11-10T13:00:00Z..2026-11-10T15:00:00Z`.
- Stream consumer high-water: `56417 + 55937 + 55802 = 168156`; final lag `0`.
  - Resumed batch: 31,156 events, 1,000 duplicates, 99 OHLCV rows.
  - Raw log: `evidence/stream/T25-stream-final_20261129T200208Z.log`
- Gold: `mart_market=2`, `mart_sentiment=1`, `mart_ml=2` rows.
- Serving: `market=2`, `sentiment=1`, `registry=11`;
  logical hash `c4cc209f1cc10b81cc9a7338b2ef716f25ff67a549988a638fb899295fc466a6`.
- `quality`: `status=pass suites=7`.
  - Evidence: `evidence/dq/dq_report-T25-final_20261129T200208Z.json`

## UI evidence

- Screenshots: PASS for dashboard, catalog, docs.
  - Metadata: `evidence/deploy/screenshots-c3d_20261129T200006Z_d7efe7a.json`
  - `evidence/deploy/dashboard-c3d_20261129T200006Z.png`
  - `evidence/deploy/catalog-c3d_20261129T200006Z.png`
  - `evidence/deploy/docs-c3d_20261129T200006Z.png`
- Dashboard shows last BTCUSDT price `74,399.99`, volatility `0.001005`,
  sentiment `0.255`; prediction panel says `belum ada model`.
- Catalog shows `Dataset cocok 11`; docs returns HTTP 200.

## Known limits

- Only BTCUSDT has rows in the two-hour replay window; ETH/BNB/SOL/XRP remain
  empty but are still accepted by the API allowlist.
- Freshness is `stale` because the replay is historical; this is expected.
- ML registry/champion is empty, so the prediction panel shows `belum ada model`.
- The clean project volumes were removed after this evidence capture; the main
  developer stack was restored separately.
