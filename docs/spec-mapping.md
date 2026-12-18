# Spec Mapping — BMIP

| Field | Nilai |
|---|---|
| Status | Diperbarui 2026-12-18 untuk rilis `v1.1-topic-context` (`main` = `dev`) |
| Source of truth | `ARCHITECTURE.md`, `README.md`, `docs/workplan-minggu-ini.md` |
| Catatan | `Spek.md` tidak tersedia di repository; ID F-01..F-20 direkonstruksi dari `ARCHITECTURE.md` |
| Kebijakan bukti | Lihat `evidence/README.md` dan `evidence/index.md` |

Legenda status:

- **Terimplementasi** — kode/konfigurasi ada dan punya perintah verifikasi.
- **Partial** — ada, tetapi ada deviasi yang dicatat.
- **Rencana** — belum ada; masuk workplan.

Status di dokumen ini **bukan** klaim PASS. PASS hanya boleh ditulis setelah
perintah verifikasi dijalankan dan buktinya dicatat di `evidence/index.md`.

## 1. Kebutuhan fungsional

| ID | Kebutuhan | Implementasi utama | Cara verifikasi | Status |
|---|---|---|---|---|
| F-01 | Sumber batch Bluesky dan stream Binance | `src/bmip/ingestion/`, `src/bmip/ingestion/kafka.py` | `make ingest-once`, `make ingest-live` | Terimplementasi |
| F-02 | Kontrak event dengan timestamp dan ID unik | `contracts/`, `src/bmip/ingestion/contracts.py` | `pytest tests/unit/test_contracts.py` | Terimplementasi |
| F-03 | Ingestion batch, replay, dan backfill | `src/bmip/ingestion/social.py`, `scripts/backfill_*.py` | `make replay`, `python scripts/backfill_binance.py` | Terimplementasi |
| F-04 | Stream market, offset, restart, DLQ | `src/bmip/ingestion/kafka.py`, `src/bmip/transform/stream.py` | `make stream-once`, `make stream-lag` | Terimplementasi |
| F-05 | Bronze mentah dan replay idempoten | `src/bmip/ingestion/`, `dbt/models/staging/` | `make replay` dua kali | Terimplementasi |
| F-06 | Silver tervalidasi dan deduplikasi | `src/bmip/transform/`, `dbt/models/silver/` | `pytest tests/unit/test_silver.py` | Terimplementasi |
| F-07 | Tiga gold mart: market, sentiment, ML | `dbt/models/marts/`, `scripts/build_gold.py` | `make gold` | Terimplementasi |
| F-08 | Kualitas data GX, severity, karantina | `src/bmip/quality/`, `gx/suites/` | `make quality` | Terimplementasi |
| F-09 | Orkestrasi Prefect, retry, backfill | `src/bmip/flows/`, `prefect.yaml` | `make prefect-deploy` | Terimplementasi |
| F-10 | Lakehouse MinIO + Iceberg + Lakekeeper | `deploy/compose.base.yml`, `src/bmip/transform/iceberg.py` | `make dev-up`, `make doctor` | Terimplementasi |
| F-11 | Query API minimal sepuluh endpoint | `src/bmip/api/` | `curl /openapi.json` | Terimplementasi |
| F-12 | Serving PostgreSQL dan query rentang | `src/bmip/serving/`, `src/bmip/api/routers/market.py` | `make serving`, `make e2e-smoke` | Terimplementasi |
| F-13 | Dashboard Streamlit dan Grafana | `src/bmip/dashboard/`, `deploy/observability/` | buka `:8501` dan `:3000` | Terimplementasi |
| F-14 | Analisis sentimen | `src/bmip/transform/social.py`, `dbt/models/marts/mart_sentiment.sql` | `make gold` | Terimplementasi |
| F-15 | Training, registry, inference, drift, retraining | `src/bmip/ml/`, `scripts/w2a_train.py`, `scripts/c3b_drift.py` | `python scripts/c3b_*.py` | Terimplementasi; promosi live dan clean-clone registry terverifikasi di C4 |
| F-16 | Observability, metrics, log, alerting | `src/bmip/observability/`, `deploy/observability/` | `make metrics-check` | Terimplementasi |
| F-17 | Keamanan: auth, RBAC, TLS, scan, ACL | `src/bmip/api/`, `deploy/traefik/`, `scripts/w2c_scan.py` | `make scan-w2c`, `make c3c-acl` | Terimplementasi |
| F-18 | Governance, katalog, lineage | `src/bmip/catalog/`, `dbt` OpenLineage | `make c3c-catalog`, `make c3c-governance` | Terimplementasi |
| F-19 | Recovery, restart, fault injection, benchmark | `scripts/w2d_backup.py`, `scripts/w2d_restore.py`, `scripts/w2d_benchmark.py`, `scripts/c3d_faults.py`, `scripts/c3d_b1_b2_probe.py`, `scripts/c3d_cold_cache.py` | `make backup`, `make restore`, `python scripts/w2d_benchmark.py --smoke`, `python scripts/c3d_faults.py` | Ditutup di D3: B1/B2 + cold cache PASS; smoke benchmark 18 baris PARTIAL dengan deviasi terdokumentasi; matriks fault 10 skenario (6 PASS, 4 PARTIAL); evidence `evidence/benchmark`, `evidence/faults`, `evidence/recovery` |
| F-20 | Dokumentasi, evidence index, demo | `README.md`, `ARCHITECTURE.md`, `evidence/` | `git status`, `evidence/index.md` | Ditutup di D4 — evidence index diperbarui; clean clone `dev@752b76e` PASS dengan deviasi; demo N1 5 route `200`; rilis `v1.1-topic-context` di `main` |

## 2. Sebelas aspek penilaian

| Aspek | Implementasi | Status |
|---|---|---|
| Environment | `deploy/compose.base.yml`, `deploy/compose.dev.yml`, `deploy/compose.ml.yml` | Terimplementasi; `dev-up` memuat overlay ML |
| Ingestion | `src/bmip/ingestion/` | Terimplementasi; backfill Binance/Bluesky dan replay terverifikasi (evidence backfill) |
| Processing | `src/bmip/transform/`, `dbt/models/` | Terimplementasi |
| Storage | MinIO, Iceberg, Lakekeeper | Terimplementasi |
| Query Layer | FastAPI, DuckDB, PostgreSQL serving | Terimplementasi |
| Machine Learning | `src/bmip/ml/`, MLflow | Terimplementasi; retrain mingguan, promosi live, dan clean-clone registry terverifikasi |
| Dashboard and Visualization | Streamlit, Grafana | Terimplementasi |
| Alerting | Prometheus, Alertmanager, notifier | Terimplementasi |
| Security | API key, RBAC, TLS, Tailscale ACL | Terimplementasi |
| Governance | Katalog, registry, lineage, audit | Terimplementasi |
| Orchestration | Prefect flows dan deployment | Terimplementasi |

## 3. Deviasi dan pekerjaan yang tercatat

| Gap | Dampak | Status | Task |
|---|---|---|---|
| `main` pernah tertinggal dari `dev` | Repo publik terlihat skeleton | Ditutup di A1 | A1 |
| Evidence lama dihapus di `3e36b39` | Klaim lama tidak punya file | Partial; tersedia di history | A1 |
| `dev-up` tanpa MLflow | API unhealthy | Ditutup di A1 | A1 |
| Review PR nol | DoD review belum terpenuhi | Proses baru: reviewer rotasi | Semua |
| Coverage tidak digerbang | Klaim 40% tidak otomatis | Ditutup di A1 | A1 |
| Four-node: N1 SPOF, firewall/hosts, N3/N4 belum diukur | Deployment belum tuntas | Ditutup di D2 — hosts 10 nama `*.bmip.local` + firewall `BMIP Tailscale` scoped tailnet di N1–N4, N3/N4 terukur, 7/7 target Prometheus `up`, stream N1 `9101` up, ACL offline PASS (live user-plane tidak dijalankan: tidak ada perangkat `tag:bmip-user`), SPOF N1 terdokumentasi (`evidence/deploy/node-hardening_*_20261218.json`) | D2 |
| Promosi live dan clean-clone registry | Klaim ML belum penuh | Ditutup di C4 | C4 |
| `gold-market-lag` critical di snapshot live | Gate gold belum hijau penuh | Ditutup di D1; lag 59 m ≤ 90 m (`evidence/dq/dq_report_20261215T143819Z.json`) | D1 |
| Fault injection dan benchmark | Hasil lama tidak lengkap | Ditutup di D3 dengan deviasi — B1/B2 PASS (speedup 3,83×), cold cache PASS, smoke benchmark 18 baris PARTIAL (`dq-runtime` 6 critical: 5 `missing-dataset` tabel B + `gold-market-lag`; `cadvisor` fallback `docker stats`; `b2` indikatif), matriks fault 6 PASS/4 PARTIAL (`api-replica` container lokal N1 bukan N2, `circuit` chaos entrypoint tidak tersedia, `disk` di-skip demi volume demo, `n2` host terpisah); evidence `evidence/benchmark`, `evidence/faults`, `evidence/recovery` | D3 |
| Ingestion sosial live bisa nol post | Live run gagal keras | Partial | A3 |
| Data demo historis | Freshness stale | Partial | A4 |
| `Spek.md` tidak ada | F-01..F-20 hasil rekonstruksi | Dicatat | A1 |
| GX Data Docs static | Bukan renderer resmi | Backlog P1, bukan gate D1 | D1 |

## 4. Spesifikasi tambahan

| Spesifikasi | Implementasi | Status |
|---|---|---|
| Backfill Binance dan Bluesky | `scripts/backfill_binance.py`, `scripts/backfill_bluesky.py` | Terimplementasi (A2/A3; evidence backfill 2026-12-12 dan clean clone 21.600 baris 2026-12-18) |
| Retrain mingguan | `prefect.yaml` (`0 2 * * 0`) + `docs/runbooks/retraining.md` | Terimplementasi (C1; evidence train-weekly 2026-12-16, alert `BmipTrainingStale`, runbook retraining; champion N1 v3 `e2_ridge` 2026-12-18) |
| Sentimen per topik | `silver.social_post_topic`, `gold.mart_sentiment_topic` | Terimplementasi (B1, offline + evidence API 2026-12-15) |
| Konteks penyebab harga | `src/bmip/transform/context.py`, `gold.mart_context_price_link` | Terimplementasi (B2, offline + evidence API 2026-12-15) |
| Feast fitur topik & konteks | `feature_repo/features.py` (`sentiment_topic_1h`, `context_1h`), `gold.mart_ml` (+13 kolom) | Terimplementasi (B3, parity 3.830 baris) |

## 5. Riwayat

- 2026-11-30: close-out C3-D, tag `v1.0-demo`.
- 2026-12-05: PR #6 four-node, PR #7 cleanup, PR #8 runbook URLs.
- 2026-12-12: baseline baru; mapping ini menggantikan versi yang menautkan
  evidence yang sudah dihapus.
- 2026-12-13: B1 sentimen per topik (matcher, silver, dbt, mart, endpoint,
  panel dashboard) diverifikasi offline.
- 2026-12-15: evidence API B1 `/v1/sentiment/topics` (BTCUSDT + MARKET)
  tercatat di `evidence/index.md`; host membaca lake via fallback PyIceberg.
- 2026-12-15: B2 konteks penyebab (`silver.social_context`,
  `gold.mart_context_hourly`, `gold.mart_context_price_link`, endpoint
  `/v1/context/latest` + `/v1/context/causes`, panel dashboard) terverifikasi
  offline dan evidence API tercatat di `evidence/index.md`.
- 2026-12-15: B3 fitur topik/konteks ditambahkan ke `gold.mart_ml` dan Feast
  (`sentiment_topic_1h`, `context_1h`); 5 feature view materialized, parity
  3.830 baris lulus, feature age online sesuai SLO.
- 2026-12-15: closeout D1 — katalog 16 dataset (5 tabel baru B), 12 suite DQ
  lulus, freshness `sentiment_topic`/`context` terdaftar dan `ok`, lineage
  tabel baru terverifikasi lewat API.
- 2026-12-15: kandidat rilis `v1.1-topic-context` — PR #14–#18 squash-merge ke
  `dev` dengan deviasi review C; `main` tidak diubah (tetap `99a3117`,
  `v1.0.1-final`) dan PR #19 (`dev → main`) ditutup tanpa merge; clean clone
  core pipeline PASS (stack inti fresh volume, lihat
  `evidence/deploy/clean_clone_20261215T154500Z.json`); demo N1 terblokir karena
  `bmip-n1` offline (`evidence/deploy/demo_n1_20261215T154500Z.json`).
- 2026-12-18: close-out D1 — `gold-market-lag` lulus (lag 59 menit ≤ 90 menit)
  pada `evidence/dq/dq_report_20261215T143819Z.json`; GX Data Docs dipindah ke
  backlog P1, bukan gate D1.
- 2026-12-18: close-out D2 — hosts + firewall `BMIP Tailscale` (TCP, remote
  `100.64.0.0/10`) terverifikasi di N1–N4; N3/N4 terukur; container dan
  endpoint health N1–N4 lolos; 7/7 target Prometheus `up`; `stream-processor`
  listen di N1:9101; ACL offline PASS, live user-plane `status_only` karena
  tidak ada perangkat `tag:bmip-user`; N1 SPOF + mitigasi dicatat di
  `docs/runbooks/node-profiles.md`.
- 2026-12-18: close-out D3 — skrip benchmark/fault dipulihkan; B1 (12→1 file)
  dan B2 (speedup 3,83×) PASS; cold cache PASS (restart 17,6 s); smoke
  benchmark 18 baris PARTIAL; matriks fault 10 skenario 6 PASS/4 PARTIAL
  (MinIO percobaan pertama FAIL lalu rerun PASS; deviasi `api-replica`,
  `circuit`, `disk`, `n2` dan relay TCP lokal N1 dicatat). Training smoke
  mempromosikan champion N1 v2→v3 (`e2_ridge`, gate MAE +7,9848%, v2
  archived); API-1 melayani `/v1/model/latest` v3.
- 2026-12-18: close-out D4 dan rilis `v1.1-topic-context` — CI offline 284
  test PASS, coverage 51,40%; clean clone `dev@752b76e` di project
  `bmip-d4-clean` PASS dengan deviasi (health 17 check PASS, dbt 63/63, gold
  `mart_market` 361 baris, `mart_ml` 361, e2e PASS, benchmark clean-clone
  PARTIAL hanya `inference` karena registry fresh kosong, backfill 21.600
  baris); demo N1 5 route (`api`/`app`/`catalog`/`docs`/`grafana`) `200`;
  `api-2` N2 healthy (`lake`/`serving` true dari N1); `dev` di-merge ke `main`
  dan tag `v1.1-topic-context` dibuat.
