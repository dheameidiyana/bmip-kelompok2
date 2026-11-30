# Evidence Index

Setiap klaim pada demo harus punya file bukti di direktori ini.

## Format nama file

```text
evidence/<area>/<ID>_<YYYYMMDDTHHMM>_<git-sha-pendek>.<ext>
```

Contoh: `evidence/tests/T04_20261113T1800_a1b2c3d.txt`

## Header wajib untuk file teks

```text
id        : T-04
timestamp : 2026-11-13T18:00:00Z
commit    : a1b2c3d
command   : make test
result    : PASS
owner     : dhea
```

## Environment

Isi saat evidence freeze:

- Commit SHA: `937a0ef` (commit kode dan docs yang diuji)
- Profil compose: `dev` (`deploy/compose.base.yml` + `deploy/compose.dev.yml`)
- OS / Docker / Compose: Windows 11 Home 10.0.26200 / Docker 29.7.2 / Compose 5.5.0
- Python: 3.11.9
- Tanggal: 2026-11-11
- Tag `w1-a-ok` menunjuk commit final W1-A setelah evidence ini di-commit.

W1-C menambahkan:

- Commit SHA: lihat header `commit` di tiap file W1-C (kode diuji: `3742fe9`).
- Base branch: `feat/silver-lois` (`fdaf360`), yaitu tag `w1-b-ok`; W1-B masuk ke
  `dev` lewat PR W1-C.
- Python: 3.11.9, Great Expectations 1.25.0, VADER 3.3.2.
- Lint: `ruff` + `sqlfluff` (config `.sqlfluff`) bersih; `e2e-smoke` PASS.
- Data: replay nyata Binance Vision `BTCUSDT-aggTrades-2026-11-10` pukul
  14:00-17:00 UTC, plus dua post fixture W1-A.
- Tag `w1-c-ok` menunjuk commit final W1-C setelah evidence di-commit.

C3-D menambahkan:

- Branch: `slot/c3-d-lois`, basis `slot/c3-c-vio` (`07429ef`).
- Commit awal close-out: `5cc2b6c` (recovered verification logs dan alert
  deliveries) dan `66e1028` (W2-D recap deck).
- Commit final: tag `v1.0-demo` (setelah manifest + probe B1/B2); merge PR #5
  di `a452725`. Isinya: T-42 matrix, cold cache, B1/B2 probe, gitleaks fix,
  dan kompatibilitas MLflow 3.18.
- Tag final: `v1.0-demo` dan `c3-d-ok` pada commit final tersebut.
- PR #5 sudah merged ke `dev`; review approval diminta ke Dhea/Vio/Lois dan
  belum masuk saat freeze (satu-satunya item proses yang terbuka).
- Tanggal mulai: 2026-11-28; evidence diverifikasi ulang 2026-11-30.
- Baseline Phase 0 dijalankan dari branch ini; seluruh evidence C3-D ditambahkan
  sebagai file baru tanpa mengubah evidence W2/C3 yang sudah ditandatangani.

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| CP1 | deploy | `deploy/health_20261128T0045_b1b5dce.md` | PASS | dev stack: traefik, redpanda, postgres-core, minio, lakekeeper, api, api-2, dashboard |
| DQ-01..DQ-08 | dq | `dq/dq_report_c3d_20261128T004354Z.json` | PASS | 8/8 kasus sesuai harapan; baseline 7 suite hijau; 7 critical diblokir, 1 warning lanjut |
| DQ-01..DQ-08 | dq | `dq/DQ-01_20261128T004354Z.json` .. `dq/DQ-08_20261128T004354Z.json` | PASS | satu file per kasus: mutasi, rule, status, gate, quarantine action |
| QUARANTINE | dq | `dq/quarantine_c3d_20261128T004354Z.jsonl` | PASS | record DQ-01 (schema), DQ-03 (ohlc), DQ-05 (label leakage) |
| DQ-RUNNER | scripts | `scripts/c3d_dq_matrix.py` | PASS | runner deterministik untuk fixtures dan evidence; tidak menimpa `dq_report.json` W1-D |
| T-01..T-42 | tests | `tests/C3D_sweep_20261128T005958Z.json` | 41 PASS, 1 PARTIAL | sweep 2026-11-28; T-42 ditutup 2026-11-30 dengan closeout matrix |
| T-42 | benchmark | `benchmark/matrix_c3d_20261128T005603Z.csv`, `benchmark/closeout_20261130T0715/matrix.csv` | PASS | B1-B4 + throughput PASS; rerun 2026-11-30: DQ 41 s, training 46 s, inference 100/100 `ok`, API PASS |
| T-42-COLD | benchmark | `benchmark/cold-cache_20261130T071931Z.json` | PASS | restart 12,4 s; latest 29 ms cold vs 31 ms p50 warm; range 95 ms vs 106 ms; OS page cache tidak di-flush |
| T-42-B1 | benchmark | `benchmark/b1-compaction-probe_20261130T074543Z.json` | PASS | 12 small file -> 1 file, 12 baris utuh, 491 ms; target 128 MB belum tercapai di probe |
| T-42-B2 | benchmark | `benchmark/b2-partition-probe_20261130T074543Z.json` | PASS | 10 partisi x 5.000 baris; full 97 ms vs pruned 31 ms (3,1x) |
| SECRETS | security | `security/gitleaks.txt` | PASS | rerun 2026-11-30; allowlist false positive `dilengkapi:`; 0 findings |
| MLFLOW | ml | `scripts/w2a_train.py`, `deploy/compose.ml.yml` | PASS | MLflow 3.18: `skops_trusted_types` + `MLFLOW_ALLOW_MODEL_CODE_EXECUTION=true`; champion load dan inference `ok` |
| FAULT-01..10 | recovery | `recovery/rto.csv`, `faults/C3D_*` | 8 PASS, 2 PARTIAL | 10 skenario ARCHITECTURE 20.3; disk fill dilewati, N2 disimulasikan lewat MLflow |
| PREFECT | deploy | `deploy/prefect-deploy_20261128T033528Z_53fe04a.json` | PASS | `compact_iceberg` terdaftar, schedule aktif 01:00 UTC |
| DOCS | deploy | `deploy/docs-route-c3d_20261128T034436Z.json` | PASS | `docs.bmip.local` 200 via Traefik; `/gx/` dan `/dbt/` 200 |
| SCREENSHOTS | deploy | `deploy/*-c3d_20261128T034206Z.png` | PASS | catalog 11 dataset, docs index, dashboard tidak kosong |
| GX-DOCS | dq | `dq/gx-docs-decision-c3d_20261128T034406Z.md` | PASS (decision) | static GX renderer dipertahankan; official GX tidak diklaim |
| RETENTION | storage | `storage/retention-decision-c3d_20261128T034406Z.md` | PASS (decision) | production retention tetap dry-run |
| LOKI | logs | `logs/loki_20261128T035618Z.json` | PASS | label + 13 baris stream-processor dengan `run_id` |
| TAILSCALE | security | `security/tailscale-status_20261129T121252Z.json` | PASS | N1 + Nixia bertag; 443 allow, 8000/5432 deny |
| T-25 | deploy | `deploy/clean-clone-final_20261129T200208Z.md` | PASS (deviasi) | clone bersih, volume baru `bmip-t25-c3d`, replay 2 jam, dashboard/catalog/docs, doctor PASS |
| REHEARSAL | deploy | `deploy/rehearsal_20261128T015340Z.md` | PASS with gaps | 15 menit; gap: champion kosong; catalog UI 8502 sekarang sudah dibuktikan hidup oleh screenshot T-25 |

## Indeks

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| CP1 | deploy | `deploy/health_20261111T1404_937a0ef.md` | PASS | 6 service hijau, bucket + namespace + ops tables |
| CP1 | deploy | `deploy/compose-config_20261111T1406_937a0ef.yml` | PASS | `docker compose config --no-interpolate` profil dev |
| CP2 | tests | `tests/T01.json` | PASS | social post valid (termasuk `ingest_ts`) lolos kontrak |
| CP2 | tests | `tests/T02.json` | PASS | harga negatif ditolak di `$.price` |
| CP2 | ingestion | `ingestion/counts_20261111T1405.csv` | PASS | bronze market 3 row, social 2 row |
| CP2 | batch | `batch/ledger_20261111T1405.csv` | PASS | market `succeeded`, social `succeeded`, checksum tercatat |
| T-26 | batch | `batch/T26.json` | PASS | dua replay `skipped_identical`; counts bronze tidak berubah |
| CP3 | ingestion | `ingestion/replay_20261111T1405.txt` | PASS | log lengkap dua run replay market + social |
| E2E-W1A | e2e | `e2e/SMOKE-W1A_20261111T1406_937a0ef.txt` | PASS | health + replay + bronze counts + ledger + idempotensi |

### W1-C

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| T-03 | tests | `tests/T03.txt` | PASS | tulis ulang `post_key` yang sama; count silver tidak berubah |
| T-09 | tests | `tests/T09.txt` | PASS | dua build; lonjakan harga di masa depan tidak menggeser fitur sebelumnya |
| T-10 | tests | `tests/T10.txt` | PASS | skor VADER selalu di [-1, 1] |
| T-11 | tests | `tests/T11.txt` | PASS | `trade_id` null memblokir gate gold |
| T-12 | tests | `tests/T12.txt` | PASS | duplicate rate 2,9% hanya warning, pipeline lanjut |
| T-31 | storage | `storage/T31.txt` | PASS | kolom nullable baru terbaca; snapshot lama tetap bisa dibuka |
| T-32 | storage | `storage/T32.json` | PASS | koreksi sumber mengubah jam yang benar |
| T-33 | storage | `storage/T33.json` | PASS | dua rerun menghasilkan hash logis identik |
| DQ | dq | `dq/dq_report.json` | PASS | checkpoint GX lengkap, 7 suite |
| DQ | dq | `dq/mart-counts_20261113T2223.csv` | PASS | jumlah baris per mart |
| PII | security | `security/pii-columns_20261113T2223.txt` | PASS | tidak ada URI, DID, atau handle mentah di silver |
| DBT | dbt | `dbt/docs.png` | PASS | halaman dbt docs `mart_ml` dengan kolom dan deskripsi |
| DBT | dbt | `dbt/docs_20261113T2230.txt` | PASS | katalog model dan kolom hasil `dbt docs generate` |
| E2E | e2e | `e2e/SMOKE-W1A_20261113T2226_3742fe9.txt` | PASS | health + replay + bronze counts + ledger + idempotensi, dengan warm-up |
| Prefect | deploy | `deploy/prefect-gold_20261113T2229_3742fe9.json` | PASS | flow `transform-gold` berstatus Completed lewat worker |
| W1-C | w1c | `w1c/SUMMARY_20261113T2223.json` | PASS | ringkasan satu baris per test |

### W1-D

Environment: profil `dev`, Windows 11 / Docker 29.2.1 / Compose v5, Python 3.11.9,
replay Binance Vision 2026-11-10 13:00-14:00 UTC (90.936 trade) plus dua post
fixture. Kode diuji: `0df6000` (API) dan `a58f5d7` (dashboard). Tag `w1-d-ok`
menunjuk commit final W1-D setelah evidence ini di-commit.

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| CP1 | api | `api/smoke_20261114T0239.txt` | PASS | health, 10 endpoint, baris market, freshness, request id |
| ROUTES | api | `api/routes_20261114T0239.txt` | PASS | 14 route kanonik + 5 alias; `contracts/openapi.json` ditulis |
| T-13 | security | `security/api-401.txt` | PASS | tanpa key / key salah â†’ 401 problem+json; `/api` tetap publik |
| T-14 | tests | `tests/T14.txt` | PASS | 2 halaman live (limit=1) dan 11 halaman atas 1.002 baris, 0 duplikat |
| T-15 | tests | `tests/T15.txt` | PASS | MinIO stop â†’ 200 `X-Data-Stale: true`; pulih â†’ `false` |
| T-34 | api | `api/T34.json` | PASS | symbol, range, limit, cursor, datetime, missing range |
| T-36 | ml | `ml/T36.json` | PASS | W1-D contract; final W2-A run supersedes this row (see W2-A block) |
| IDEM | serving | `serving/loader-idempotence_20261114T0239.json` | PASS | dua load, counts + logical hash identik |
| T-37 | dashboard | `dashboard/reconciliation-draft.json` | PASS | API vs serving vs gold, 2/2 baris, 0 selisih (draft) |
| DQ | dq | `dq/dq_report_w1d_20261114T0255.json` | PASS | checkpoint GX run W1-D (`a58f5d7`); `dq_report.json` kanonik tetap milik W1-C |
| M1 | e2e | `e2e/M1_20261114T0405.txt` | PASS | bronze â†’ silver â†’ gold â†’ serving â†’ API â†’ dashboard |
| DASH | dashboards | `dashboards/streamlit_20261114T0405.png` | PASS | 4 metrik, 2 filter, "belum ada model", Poppins, palet hitam-abu-putih-navy-pink, sidebar bisa ditutup/dibuka |

### W2-A

Environment: branch `slot/w2-a-dhea`, Windows / Docker Compose dev + ML overlay,
Python 3.11.9, MLflow 3.18.0. Five symbols, 60 days of 1-minute klines, pooled
model, champion `volatility_model` version 2. Evidence closeout: 2026-11-18;
code under test: `afa8617` plus the final evidence diff. Tag `w2-a-ok-complete`
menunjuk commit close-out lengkap; `w2-a-ok-final` tetap di `38f0441` dan tag
lama `w2-a-ok` tetap di `eec3186`.

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| CP1 | ml | `ml/dataset_20261118T044935Z.json` | PASS | snapshot `mart_ml@3627445140691597595`; 7.190 baris; 5 symbol |
| CP1 | tests | `tests/T09.txt` | PASS | T-09 feature-level, 7.200 baris `mart_ml` |
| CP2 | experiments | `experiments/E1_vs_E2.md` | PASS | E1/E2 Ridge/XGBoost; E1 promoted under H0; top features |
| CP2 | experiments | `experiments/mlflow_volatility_20261118T0719Z.png` | PASS | MLflow experiment `volatility`; tags, bad challenger |
| CP2 | ml | `ml/feature_importance_20261118T143530Z.json` | PASS | model-native top features; `rv_60m` 35.60% |
| BASELINE | experiments | `experiments/baselines.md` | PASS | persistence + EWMA `alpha=0.06`, shifted one hour |
| BASELINE | experiments | `experiments/baselines_20261118T092655Z.json` | PASS | validation/test MAE, RMSE, R2, Spearman |
| T-20 | ml | `ml/T20.txt` | PASS | retrain snapshot sama; delta 0.00000000%; tolerance 1% |
| T-21 | ml | `ml/T21.json` | PASS | bad challenger v4 rejected vs champion v2; champion unchanged |
| T-36 | ml | `ml/T36.json` | PASS | 422 malformed; 200 error out-of-range; 5 symbol `ok` with `feature_ts`; stale response persisted as `status=error` |
| MODEL | ml | `ml/model-card.md` | PASS | intended use, feature importance, baselines, out-of-scope, limitations, ethical note |
| REGISTRY | ml | `ml/registry-metadata_20261118T154807Z.json` | PASS | snapshot/feature/trigger/git tags + model-card and feature-importance artifacts |
| BATCH | ml | `ml/predictions_20261118T054850Z.json` | PASS | historical 5 predictions written to `serving.predictions` |
| BATCH | ml | `ml/predictions_20261118T093616Z.json` | PASS | stale snapshot rejected; non-zero exit; cache not overwritten |
| HEALTH | ml | `ml/predictions_health_20261118T154754Z.json` | PASS | stale `ok` rows cleaned; final `stale_ok=0` |
| SCHEDULE | deploy | `deploy/prefect_w2a_20261118T155105_afa8617.json` | PASS | hourly `infer-volatility` active + 1 completed run; weekly `train-volatility` inactive |
| DRIFT | ml | `ml/drift_20261118T092731Z.json` | PASS | holdout reference vs 7 production days; PSI 0.2; 7 flags |
| CLOSEOUT | tests | `tests/w2a_complete_20261118T155136Z.txt` | PASS | pytest 153 + ruff clean on complete worktree |


### W2-B

Environment: branch `slot/w2-b-vio`, base `slot/w2-a-dhea` (`6fbcf98`),
Windows 11 / Docker Compose dev, Python 3.11.9, Prometheus v2.55.1,
Alertmanager v0.27.0, Grafana 11.3.0, cAdvisor v0.49.1. Evidence 2026-11-20;
kode yang diuji: `c9ef99a` (tag `w2-b-ok`).

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| CP1 | observability | `observability/CP1_20261120T0323_c9ef99a.json` | PASS | 6/6 target; 40 baris log; 6 field kontrak |
| CP2 | alerts | `alerts/CP2_20261120T0323_c9ef99a.json` | PASS | 16 rule, 3 kelas, 3 runbook, 5 panel business |
| CP2 | alerts | `alerts/rules_20261120T0323_c9ef99a.yml` | PASS | salinan rule yang ter-load Prometheus |
| T-39 | alerts | `alerts/T39_20261120T0304_e5369f6.md` | PASS | 3 kelas fire -> deliver -> resolve |
| T-39 | alerts | `alerts/deliveries.jsonl` | PASS | `run_id=drill-...` ikut di pesan firing dan resolved |
| T-39 | alerts | `alerts/TELEGRAM_20261120T0249_3a87740.json` | PASS | Telegram `ok: true`, HTTP 200 untuk firing dan resolved |
| T-39 | alerts | `alerts/telegram_20261121.png` | PASS | screenshot pesan Indonesia (AKTIF + SELESAI) |
| T-39 | alerts | `alerts/telegram_20261120.png` | arsip | format lama sebelum perbaikan |
| T-37 | dashboard | `dashboard/reconciliation_20261120T0324_c9ef99a.json` | PASS | API vs SQL vs Iceberg, 24 jam dan 7 hari, 0 selisih |
| LOG | logs | `logs/sample_20261120T0323_c9ef99a.jsonl` | PASS | `run_id`, `request_id`, `service`, `severity` |
| LOG | logs | `logs/error_20261120T0324_c9ef99a.jsonl` | PASS | satu baris `severity=ERROR` dengan traceback |
| LOG | logs | `logs/diagnosis_error_20261120T0324_c9ef99a.json` | PASS | frame gagal dan baris exception terakhir |
| LOG | logs | `logs/dashboard_20261120T0334_b52ce90.jsonl` | PASS | dashboard JSON log, `service=dashboard` |
| DASH | dashboards | `dashboards/grafana-pipeline_20261120T0324_c9ef99a.png` | PASS | URL dan range tertulis di panel; 6 target hijau |
| DASH | dashboards | `dashboards/grafana-business_20261120T0324_c9ef99a.png` | PASS | harga, volatilitas, sentimen berisi; prediksi kosong |
| E2E | e2e | `e2e/SMOKE-W1A_20261120T0150_ee4c8bf.txt` | PASS | health, replay, bronze, ledger, idempotensi |
| M1 | e2e | `e2e/M1_20261120T0323.txt` | PASS | bronze -> silver -> gold -> serving -> API -> dashboard |
| DQ | dq | `dq/dq_report.json` | PASS | 7 suite, 0 critical, 0 warning |
| SUM | w2b | `w2b/SUMMARY_20261120T0324_c9ef99a.json` | PASS | ringkasan run terakhir |
| ML | deploy | `deploy/mlflow-health_20261121T0532_a6b33fc.json` | PASS | MLflow sehat (1 worker); registry kosong, prediksi belum bisa |

### W2-C

Environment: branch `slot/w2-c-anin`, base tag `w2-b-ok` (`e7823c5`),
Windows 11 / Docker Compose dev, Python 3.11.9, Marquez 0.51.1,
Traefik v3.7.18. Evidence 2026-11-21; kode fitur W2-C: `85549b1`.

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| CP1 | lineage | `lineage/CP1_20261121T101507.md` | PASS | Marquez sehat; event dbt dengan `run_id` |
| CP1 | lineage | `lineage/first-event_20261121T101507.png` | PASS | screenshot Marquez setelah event dbt |
| CP1 | lineage | `lineage/events_20261121T101507.jsonl` | PASS | event mentah OpenLineage |
| CP2 | catalog | `catalog/CP2_20261121T101633.md` | PASS | 11 registry + 11 serving rows |
| CP2 | catalog | `catalog/registry_20261121T101633.csv` | PASS | owner, klasifikasi, retensi, saran otomatis |
| CP2 | catalog | `catalog/catalog_20261121T101633.png` | PASS | portal katalog hidup |
| T-30 | lineage | `lineage/T30.md` | PASS | bronze -> silver -> gold -> serving -> API |
| T-13 | security | `security/api-401.txt` | PASS | tanpa key -> 401 |
| T-22 | security | `security/pii-scan.txt` | PASS | tidak ada kolom PII terstruktur di silver |
| T-38 | security | `security/rbac-matrix.md` | PASS | 401/200/403/202/200 + audit rows |
| SECRETS | security | `security/gitleaks.txt` | PASS | 0 finding setelah allowlist evidence PII |
| PORT | security | `security/port-scan.txt` | PASS | hanya 80/443 di luar loopback |
| TLS | security | `security/tls.txt` | PASS | CA, SAN, redirect, HTTPS routes |
| ACL | security | `security/tailscale-acl.json` | PASS | ACL hash + `tailscale status` |
| SUM | w2c | `w2c/SUMMARY_20261121T101848_e7823c5.json` | PASS | ringkasan run |


### W2-D

Environment: branch `slot/w2-d-lois` (base tag `w2-c-ok`, `b3ffb46`), commit
`6187d41`; close-out branch `fix/w2-closeout`, commit `b2eceb1`. Windows 11 /
Docker Desktop 29.2.1, Python 3.11.9, MLflow 3.18.0 on the host. Dataset snapshot
is sparse: `gold.mart_ml` has 42 rows / 16 dates but only 9 rows / 2 valid event
dates after filtering; sentiment covers four dates. Tag `w2-d-ok` points to the
final evidence commit.

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| CP1 | recovery | `recovery/manifest_20261121T163617Z.json` | PASS | 7.338 rows from 5 databases, SHA-256 + row counts |
| CP1 | deploy | `deploy/health_20261124T0534_6187d41.md` | PASS | final 20-container health after Docker recovery |
| T-19 | recovery | `recovery/T19.txt` | PASS | restore drill returns identical business rows |
| T-40 | recovery | `recovery/T40.json` | PASS | 19 services restarted; business tables identical; offsets identical |
| FAULT | faults | `faults/stream-kill_20261123T182353.json` | PASS | kill stream, 0 duplicates, RTO 88.52 s |
| FAULT | faults | `faults/minio-kill_20261123T182601.json` | PASS | API `X-Data-Stale`, RTO 42.0 s |
| T-41 | tests | `tests/coverage.json` | PASS | 51.36% coverage, 188 tests, gate 40% |
| T-41 | tests | `tests/T41_20261125T040800Z.txt` | PASS | close-out rerun: 188 tests, 51.36% |
| T-41 | tests | `tests/T41_20261124T050900Z.txt` | PASS | W2-D original run: 186 tests, 51.30% |
| T-42 | benchmark | `benchmark/matrix.csv` | PARTIAL | 16 rows: 13 core + 3 throughput; API and throughput pass, ML/DQ partial |
| T-42 | benchmark | `benchmark/summary.md` | PARTIAL | bottleneck conclusion + partial blockers |
| T-42 | benchmark | `benchmark/resources.csv` | PASS | 20 container samples from cAdvisor/docker stats |
| T-25 | deploy | `deploy/clean-clone.log` | PASS (deviasi) | install, stack, governance, catalog, dashboard, API; dua deviasi tercatat |
| T-25 | deploy | `deploy/clean-clone-dashboard.png` | PASS | dashboard menampilkan harga dan volatilitas, bukan kosong |
| T-25 | deploy | `deploy/clean-clone-catalog.png` | PASS | katalog menampilkan 11 dataset |
| T-25 | deploy | `deploy/health_20261125T0259_f4d7e9f.md` | PASS | clean-clone doctor health |
| T-25 | e2e | `e2e/SMOKE-W1A_20261125T0323_ab6010e.txt` | PASS | W1-A gate rerun di clean clone |
| SEC | security | `security/gitleaks.txt` | PASS | git + dir, 0 findings setelah sanitasi |
| SEC | security | `security/tailscale-acl.json` | PASS | ACL hash + status ringkas; identitas peer diredaksi |

Benchmark highlights:

- API latest p95: 52.592 / 100.452 / 86.607 ms (target <300 ms).
- API range 14d p95: 550.198 / 357.258 / 361.301 ms (target <2 s).
- DQ runtime: 60.061 s, partial; one critical `gold_market:gold-market-lag`
  because the latest event date is far behind wall clock.
- Training: 28.526 s, partial; `dataset needs at least three event dates`.
- Inference: 100/100 `not_available`, p95 113.733 ms; no champion in registry.
- cAdvisor host: CPU 0.000%, memory 2.682 GiB.
- B2: full scan 724.375 ms vs partition-pruned 48.905 ms (42 vs 5 rows);
  partial because the dataset is too small to be representative.
- Throughput replay: 600.000 messages per run, 0 errors, 0 duplicates,
  999.999 / 999.996 / 999.998 trade/s, p95 3.682 / 3.265 / 4.395 ms.
  Run 3 was rerun clean after the Docker restart; all three runs are consistent.

### C3-A

Environment: branch `slot/c3-a-anin`, base `dev` (`3155aa5`), code commit
`b7c5bcd`, evidence/tag commit `0043fb1`. Windows 11 / Docker Desktop 29.2.1,
Python 3.11.9, Traefik 3.7.18, Toxiproxy 2.12.0, Trivy 0.76.2.

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| T-16 | tests | `tests/T16.txt` | PASS | 30 request, 15 ke `api-1`, 15 ke `api-2`; semua 200 |
| T-17 | tests | `tests/T17.txt` | PASS | `api-2` stop, 30 request ke `api-1`, 0 5xx |
| T-18 | tests | `tests/T18.txt` | PASS | latency 2s -> 24x503 -> recovery 200 |
| API2 | deploy | `deploy/api2-health_*.md` | PASS | dua replica healthy |
| TRIVY | security | `security/trivy.txt` | PASS | 0 HIGH/CRITICAL pada api + dashboard |
| PORT | security | `security/c3a-port-scan.txt` | PASS | luar loopback hanya 80/443 |
| RATE | security | `security/rate-limit.txt` | PASS | 336x200 + 264x429 pada router uji |
| TLS | security | `security/tls-c3a.txt` | PASS | TLS + HSTS `max-age=31536000` |
| AUDIT | security | `security/audit.csv` | PASS | 100 baris `ops.audit_log` |
| DASH | dashboard | `dashboard/w3_*.png` | PASS | 8 tab + korelasi 5 symbol |
| DATA | ml | `ml/backfill_20261125T050308Z.json` | PASS | 108.000 bar, 15 hari, 5 symbol |


### C3-B

Environment: branch `slot/c3-b-dhea`, base `c3-a-ok` (`c8e362b`). Feast 0.68.0,
PostgreSQL online store, MLflow 3.18.0, Prefect 3.9.x. T-20/T-21 rerun and
synthetic drift evidence added 2026-11-27.

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| CP1 | ml | `ml/feast-apply_20261125T143300Z.json` | PASS | 3 feature views, materialized, online probe ~3.8 ms |
| CP2 | ml | `ml/pit-parity_20261125T143348Z.json` | PASS | 7.190 rows, identical feature hash |
| CP2 | ml | `ml/feature-age_20261125T143446Z.json` | PASS | 5 symbols, 3.600 s at replay as-of |
| CP3 | ml | `ml/drift_20261125T143419Z.json` | PASS | PSI + KS + rolling MAE persisted, trigger required |
| CP3 | ml | `ml/promotion_20261125T143430Z.json` | PASS | controlled accept/archive and reject paths |
| CP2 | ml | `ml/feature-age_20261126T230427Z.json` | PASS | feast source, 5 symbols, 3.600 s |
| CP3 | ml | `ml/drift_20261126T222406Z.json` | PASS | trigger_required true (PSI rv_60m 1.45) |
| CP3 | ml | `ml/train_20261126T223855Z.json` | PASS | retrain run; challenger rejected |
| CP3 | ml | `ml/retrain-schedule_20261127T060822Z.png` | PASS | weekly Sunday 02:00 schedule + retrain run |
| CP3 | ml | `ml/drift-trigger_20261127T061011Z.png` | PASS | drift triggers train (early bug run, fixed) |
| DRIFT | dashboard | `dashboard/w3_drift.png` | PASS | Grafana BMIP - Drift panels |
| E3 | ml | `ml/per-symbol_20261125T143428Z.json` | PASS | pooled wins MAE; comparison-only |
| E3 | ml | `ml/inference-compare_20261125T143428Z.csv` | PASS | latest per-symbol inference comparison |
| E3 | ml | `ml/inference-compare_20261125T143428Z.png` | PASS | inference bar chart |
| SUM | experiments | `experiments/E3_vs_pooled.md` | PASS | pooled vs per-symbol table |
| CP1 | ml | `ml/feast-apply_20261126T165830Z.txt` | PASS | feast apply + materialize; online read 35 ms |
| CP1 | ml | `ml/online-latency_20261126T165830Z.txt` | PASS | online latency 35.06 ms < 50 ms |
| CP2 | ml | `ml/feature-age_20261126T230427Z.png` | PASS | 5 symbols, 3600 s < 7200 s |
| CP3 | ml | `ml/T20.txt` | PASS | rerun 2026-11-27; delta 0.00000000% |
| CP3 | ml | `ml/T21.json` | PASS | rerun 2026-11-27; challenger v9 rejected, champion v2 |
| CP3 | ml | `ml/drift-synthetic_20261127T040246Z.json` | PASS | synthetic drift; trigger_required true; PSI ~8 |
| BATCH | ml | `ml/predictions_20261118T093616Z.json` | PASS | stale age 120962 s > 7200 s rejected (`status=error`) |

### C3-C

Environment: branch `slot/c3-c-vio`, base `slot/c3-b-dhea` (`eedb5ee`).
Windows 11 / Docker Desktop 29.7.2, Python 3.11.9, PyIceberg 0.12.0,
Streamlit 1.67.0, dbt 1.12.7.

| ID | Area | File | Status | Catatan |
| --- | --- | --- | --- | --- |
| CP1 | deploy | `deploy/compose-3node.yml` | PASS | `docker compose config` 3 node |
| CP1 | deploy | `deploy/compose-4node.yml` | PASS | `docker compose config` 4 node |
| CP1 | deploy | `deploy/nodes_20261127T164629Z.json` | PASS | placement + four node configs |
| CP1 | deploy | `deploy/two-node-live_20261127T165614Z.json` | PASS | N1+N2 services live; N1 host-port proxy gap recorded |
| CP1 | security | `security/tailscale-acl_20261129T121152Z.json`, `security/tailscale-status_20261129T121252Z.json` | PASS | offline + live: 443 allow, 8000/5432 deny |
| CP1 | logs | `logs/loki_20261128T035618Z.json` | PASS | Loki/Promtail runtime; labels + 13 stream-processor `run_id` lines |
| CP1 | e2e | `e2e/SMOKE-W1A_20261127T1833_8d1f7c3.txt` | PASS | health + replay + bronze + ledger + idempotence |
| CP2 | catalog | `catalog/migration_20261127T121956Z.json` | PASS | pg_trgm + tsvector + governance columns |
| CP2 | catalog | `catalog/governance_20261127T123615Z.json` | PASS | register/change/deprecate/delete + audit |
| CP2 | catalog | `catalog/metadata-test_20261127T123931Z.txt` | PASS | 11 datasets, serving parity |
| CP2 | catalog | `catalog/search_20261127T124116Z.txt` | PASS | 5 search queries, 11 datasets |
| CP2 | catalog | `catalog/views_20261127T124116Z.json` | PASS | five views, quality pass |
| CP3 | deploy | `deploy/docs-hosting_20261127T132119Z.json` | PASS | nginx 8089 + dbt/GX HTTP 200 |
| CP3 | deploy | `deploy/docs-hosting_20261127T185821Z.json` | PASS | 9 keys uploaded to `s3://docs/` |
| CP3 | storage | `storage/compaction_20261127T155958Z.json`, `storage/retention_20261127T155958Z.txt` | PASS | 3 gold tables, fixture retention 3 -> 2 |
| CP3 | storage | `storage/orphans_20261127T195321Z.json`, `storage/orphans_20261127T195612Z.json` | PASS | 103 + 3 orphan files removed; 0 remaining |
| CP3 | storage | `storage/prefect-compact-iceberg_20261127T185626Z.json` | PASS | flow Completed with compact + expiry + fixture |
| DOC | docs | `../docs/data-dictionary.md` | PASS | 11 dataset, live schemas |

Loki/Promtail runtime evidence is now complete: the images were pulled,
`make c3c-loki` passed, and the evidence records 13 stream-processor lines with
`run_id` (`logs/loki_20261128T035618Z.json`).

The live Tailscale ACL check is also complete. `nixia` is tagged
`tag:bmip-user`, the laptop is tagged `tag:bmip-n1`, and the live test allows
443 while denying 8000 and 5432
(`security/tailscale-status_20261129T121252Z.json`). Catalog/docs PNG
screenshots were captured in C3-D (`deploy/*-c3d_20261128T034206Z.png`).
