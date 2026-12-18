# Evidence Index

Status: aktif sejak 2026-12-12.

Bukti historis sebelum commit `3e36b39` (cleanup repo) masih tersedia di Git
history. Untuk melihatnya:

```bash
git show 3e36b39^:evidence/README.md
git ls-tree -r --name-only 3e36b39^ evidence/
```

## Bukti terkurasi

| Area | File | Klaim | Cara regenerasi |
|---|---|---|---|
| deploy | `deploy/health_20261212T0450_90f42e4.md` | `dev` stack PASS (16 check) | `python scripts/doctor.py --evidence` |
| deploy | `deploy/health_20261212T0638_16683bf.md` | `dev` stack PASS setelah backfill | `python scripts/doctor.py --evidence` |
| deploy | `deploy/clean_clone_20261215T154500Z.json` | Clean clone dev `14066ac`: replay, stream, backfill, gold, serving, API host PASS; partial (stack inti fresh volume, dashboard/full dev-up tidak dijalankan) | clone `dev` ke folder baru, project Compose `bmip-clean2` volume baru, ikuti evidence rincian |
| deploy | `deploy/clean_clone_c4_20261217T152825Z.json` | C4 clean clone `feat/c4-promotion@1ee3c53`: fresh volume `bmip-c4-clean`, backfill 230.400 baris, gold 3.840 baris, registry champion v5, prediksi 7 baris, API `/v1/model/latest` + `/v1/predict` `200`, dashboard health `200` | clone branch ke folder baru, jalankan stack fresh, replay/backfill/gold, `python scripts/w2a_train.py --feature-source gold --infer`, lalu `python scripts/c4_promotion_live.py` |
| deploy | `deploy/demo_n1_20261215T154500Z.json` | Demo N1 blocked: `bmip-n1` offline (last seen 10 hari) | `tailscale status`, lalu ulangi demo dari N1 setelah online |
| deploy | `deploy/nodes_20261218T092007Z.json` | D2 static: profil node1–node4 valid, compose 3-node dan 4-node ditulis tanpa secret; `configs` menunjuk `deploy/compose-3node.yml` + `deploy/compose-4node.yml` | `.venv/Scripts/python.exe scripts/c3c_nodes.py` |
| deploy | `deploy/node-hardening_n3_20261218.json` | D2 N3 `DESKTOP-IKTCBU6`: hosts 10 hostname `*.bmip.local`, rule firewall `BMIP Tailscale` (TCP, remote `100.64.0.0/10`), RAM 15.7 GB / disk 464.9 GB used, dashboard + catalog `200`, 8 container up/healthy | PowerShell elevated di N3: hosts, `Get-NetFirewallRule`, `docker ps`, `Get-CimInstance`/`Get-PSDrive` |
| deploy | `deploy/node-hardening_n2_20261218.json` | D2 N2 `vioouwp` (`100.104.204.42`): hosts 10 hostname `*.bmip.local`, firewall `BMIP Tailscale` enabled allow, 8 container termasuk API/Prefect/MLflow/Postgres-ML healthy, health `8000`/`4200`/`5000` `200` | PowerShell elevated di N2: hosts, `Get-NetFirewallRule`, `docker ps`, `Invoke-WebRequest` ke endpoint lokal N2 |
| deploy | `deploy/node-hardening_n1_20261218.json` | D2 N1 `ANIN` (`100.104.169.88`): hosts 10 hostname + DNS `api.bmip.local`, firewall `BMIP Tailscale` TCP remote `100.64.0.0/10`, 8 container (API/MinIO/Lakekeeper/Traefik/Postgres-Core/Redpanda/cAdvisor/Promtail) healthy, API `ready` (`lake`/`serving` true), model champion v2, stream `9101` listen (`poll_total 582`, lag 0), 7/7 target Prometheus `up`, re-test Grafana `200`/`200` + TCP N1→N4:3000 true | PowerShell elevated di N1: hosts, firewall, `docker ps`, API/model endpoints, `Test-NetConnection` 9101, metrics stream, query target Prometheus N4, `curl.exe` Grafana |
| deploy | `deploy/node-hardening_n4_20261218.json` | D2 N4 `LAPTOP-SCCD4168` (`100.82.255.109`): hosts 10 hostname `*.bmip.local`, firewall `BMIP Tailscale` 25 port TCP remote `100.64.0.0/10`, 9 container (Grafana/Prometheus/Alertmanager/Pushgateway/Loki/cAdvisor/exporter/promtail/notify) healthy, RAM 15.8 GB (available 2.4) disk 306.3/41.1 GB, 8 endpoint health `200`, 7/7 target Prometheus `up` | PowerShell elevated di N4: hosts, firewall, `docker ps`, `Get-CimInstance`/`Get-PSDrive`, health endpoint lokal, `Invoke-RestMethod` `/api/v1/targets` |
| api | `api/smoke_20261212T063815Z.txt` | endpoint utama dan dashboard `200` | `curl`/`Invoke-WebRequest` ke `/health/ready`, `/v1/market/latest`, `/v1/sentiment/latest`, `/v1/freshness` |
| api | `api/sentiment-topic_20261215T113413Z.json` | B1: `/v1/sentiment/topics` BTCUSDT 3 baris, MARKET 1 baris, source `lake`, `stale=false` | `LAKE_READER=pyiceberg BMIP_AS_OF=2026-12-12T00:30:00Z make api-dev` lalu `GET /v1/sentiment/topics?symbol=BTCUSDT&from=2026-11-11T00:00:00Z&to=2026-12-11T23:59:59Z&limit=3` dan `symbol=MARKET` dengan header `X-API-Key` |
| api | `api/context_20261215T120612Z.json` | B2: `/v1/context/latest` BTCUSDT + MARKET `200`, `/v1/context/causes` 48 baris; classifier `rules-v1` 91,15% non-`other` | `LAKE_READER=pyiceberg BMIP_AS_OF=2026-12-12T00:30:00Z make api-dev` lalu `GET /v1/context/latest?symbol=BTCUSDT`, `GET /v1/context/latest?symbol=MARKET`, dan `GET /v1/context/causes?symbol=BTCUSDT&from=2026-11-11T00:00:00Z&to=2026-12-11T23:59:59Z&limit=500` dengan header `X-API-Key` |
| api | `api/dod_closeout_20261215T144320Z.json` | D1: katalog 16 dataset (5 baru B), freshness `sentiment_topic` + `context` `ok` SLO 5.400 s, lineage/schema tabel baru, `/v1/sentiment/topics` + `/v1/context/latest` `200` | server API in-process (`LAKE_READER=pyiceberg`, `BMIP_AS_OF=2026-12-12T00:30:00Z`) lalu `GET /v1/freshness`, `/v1/dataset?limit=100`, `/v1/lineage/gold.mart_sentiment_topic`, `/v1/lineage/silver.social_context`, `/v1/dataset/gold.mart_context_price_link/schema`, `/v1/sentiment/topics?symbol=BTCUSDT`, `/v1/context/latest?symbol=BTCUSDT` |
| api | `api/c2_20261216T134517Z.json` | C2: `/v1/sentiment/topics` BTCUSDT 20, `/v1/context/latest` 2, `/v1/context/causes` 5; semua `200`, source `lake`, `stale=false`, header `X-Data-Source`/`X-Data-Stale` ada | host API `LAKE_READER=pyiceberg .venv/Scripts/python.exe -m uvicorn bmip.api.main:create_app --factory --host 127.0.0.1 --port 8010`, lalu `GET /v1/sentiment/topics?symbol=BTCUSDT`, `/v1/context/latest?symbol=BTCUSDT`, `/v1/context/causes?symbol=BTCUSDT` dengan header `X-API-Key` |
| serving | `serving/counts_20261212T063815Z.json` | market 3.840, sentiment 754, latest 5, predictions 3 | `python scripts/serve_load.py --counts` |
| serving | `serving/c2_20261216T134517Z.json` | C2: loader idempoten dua run, `logical_hash` sama `5571d51e…`, sentiment_topic 26, context 29, context_price_link 5; catatan deviasi rebuild/publish manual B1/B2 | `python scripts/serve_load.py --skip-registry --skip-quality` dua kali setelah gold B1/B2 ter-publish |
| catalog | `catalog/migration_20261212T063609Z.json` | migrasi `status`/`search_vector` PASS | `python scripts/c3c_migrate.py` |
| api | _(belum ada)_ | — | `make e2e-smoke` |
| backfill | `backfill/binance_klines_20261212T054112Z.json` | 230.400 bar, 5 simbol, 32 hari, 0 failure | `python scripts/backfill_binance.py --start 2026-11-10 --end 2026-12-11` |
| backfill | `backfill/bluesky_20261212T062324Z.json` | 838 post diterima, 843 terlihat, 0 failure; silver 840 post, 0 duplikat | `python scripts/backfill_bluesky.py --start 2026-11-13 --end 2026-12-11 --window-hours 12 --sleep 0.2` |
| benchmark | `benchmark/b1-compaction-probe_20261218T113849Z.json` | D3 B1: 12 file → 1 file, 12 baris tetap 12, 11.100 → 960 byte, elapsed 1.316,5 ms, candidates 1, PASS | `python scripts/c3d_b1_b2_probe.py --steps b1` di N1 (relay TCP lokal 127.0.0.1→100.104.169.88) |
| benchmark | `benchmark/b2-partition-probe_20261218T113849Z.json` | D3 B2: 10 partisi × 5.000 baris, full 50.000 baris / pruned 5.000 baris, 257,4 ms vs 67,2 ms, speedup 3,83×, PASS | `python scripts/c3d_b1_b2_probe.py --steps b2` di N1 |
| benchmark | `benchmark/cold-cache_20261218T113942Z.json` | D3 cold cache: restart `bmip-api-1` 17,6 s; cold latest 36,2 ms (200) vs warm p50 24,3 ms; range 101,0 ms vs 99,7 ms; PASS | `python scripts/c3d_cold_cache.py --container bmip-api-1 --range-days 14` di N1 |
| benchmark | `benchmark/matrix.json`, `matrix.csv`, `resources.csv`, `summary.md` | D3 `w2d_benchmark --smoke`: 18 baris, 8 resource, PARTIAL; pass: `api-latest` p95 26,1 ms, `api-range-14d` p95 154,0 ms, `training` 89,5 s, `inference` p95 51,4 ms, `throughput-replay` 100,08 trade/s, `b1`, `b3`, `b4`; partial: `dq-runtime` (6 critical: 5 `missing-dataset` tabel B + `gold-market-lag`), `cadvisor` (fallback `docker stats`), `b2` (dataset kecil 3.840 baris, indikatif) | `python scripts/w2d_benchmark.py --smoke` di N1 |
| faults | `faults/C3D_faults_20261218T120121Z.json`, `recovery/rto.csv` | D3 matriks fault 10 skenario: 6 PASS (`producer` 92,22 s; `processor` 110,88 s; `minio` 41,16 s; `postgres` 81,62 s; `dq` 17,45 s; `clock` 0 s), 4 PARTIAL (`api-replica` 178,73 s; `circuit` chaos entrypoint tidak tersedia; `disk` di-skip; `n2` host terpisah). MinIO run pertama FAIL (`RemoteDisconnected` lalu relay diperbaiki) dan rerun `--only minio` PASS | `python scripts/c3d_faults.py` lalu `python scripts/c3d_faults.py --only minio` dan `--collect` di N1 |
| ml | `ml/dataset_20261215T122533Z.json` | B2-B3: snapshot `mart_ml@5140919656823466503` 3.830 baris, 5 simbol, 13 fitur teks non-null | `python scripts/c3b_feast_build.py` (metadata dibangkitkan dari `gold.mart_ml`) |
| ml | `ml/feast-apply_20261215T122725Z.json` | B3: 5 feature view materialized (termasuk `sentiment_topic_1h`, `context_1h`), online probe 5,5 ms | `python scripts/c3b_feast.py --skip-db-create` |
| ml | `ml/feast-apply_20261216T081456Z.json` | C1: refresh 5 feature view dari snapshot B3, online probe 2,9 ms | `python scripts/c3b_feast.py --skip-db-create` |
| ml | `ml/pit-parity_20261215T122923Z.json` | B3: parity Feast 3.830 baris x 28 fitur, `max_abs_diff=0` semua fitur | `python scripts/c3b_parity.py` |
| ml | `ml/feature-age_20261215T123014Z.json` | B3: feature age online 5.400 s (SLO 7.200 s) untuk 5 simbol, semua `ok` | `FEATURE_SOURCE=feast python scripts/c3b_feature_age.py --as-of 2026-12-12T00:30:00Z` |
| ml | `ml/train-weekly_20261216T090603Z.json` | C1: snapshot `mart_ml@5140919656823466503`, E1/E2 + gate, champion v2, prediksi 5 simbol | `python scripts/w2a_train.py --feature-source snapshot --ignore-champion` |
| ml | `ml/dataset_20261218T115628Z.json` | D3 training smoke: snapshot `mart_ml@7253050521211492746`, 3.830 baris, 5 simbol, sentiment coverage 59,79% | `python scripts/w2d_benchmark.py --smoke` (step training) di N1 |
| ml | `ml/feature_importance_20261218T115628Z.json` | D3 training smoke: importance model `e2_ridge`; top `rv_60m` 30,30%, `rv_15m` 13,43%, `sent_neg_share` 5,65% | `python scripts/w2d_benchmark.py --smoke` (step training) di N1 |
| ml | `ml/train-weekly_20261218T115628Z.json` | D3 training smoke: `e2_ridge`, gate PASS (MAE +7,9848%), champion v2→v3 (v2 archived), run MLflow `f1ee1750fb2b40adbc543d14022cd6e0`; API-1 `/v1/model/latest` v3 | `python scripts/w2d_benchmark.py --smoke` (step training) di N1 |
| ml | `ml/model-card.md` | D3: model card champion v3 `e2_ridge` (33 fitur termasuk topik/konteks), sentiment coverage 59,79%, gate PASS | `python scripts/w2d_benchmark.py --smoke` (step training) di N1 |
| experiments | `experiments/E1_vs_E2.md` | D3: E2 ridge menang (gate MAE +7,9848%, test MAE 0,0002471); E1 ridge +10,6188%; top features `rv_60m`, `sent_neg_share`, `engagement_1h` | `python scripts/w2d_benchmark.py --smoke` (step training) di N1 |
| ml | `ml/promotion-live_20261217T045757Z.json` | C4: live reject + bootstrap accept/archive, alias MLflow berubah, `/v1/model/latest` dan `/v1/predict` konsisten, gate tidak regresi; clean-clone model/prediksi terverifikasi di `deploy/clean_clone_c4_20261217T152825Z.json` | `python scripts/c4_promotion_live.py --api-key $env:BMIP_API_KEY` dengan MLflow/API aktif |
| dq | `dq/dq_report_20261215T143819Z.json` | D1: `quality.py --scope all` PASS 12 suite, termasuk 5 suite baru `social_post_topic`, `social_context`, `mart_sentiment_topic`, `mart_context_hourly`, `mart_context_price_link` | `python scripts/quality.py --scope all --output evidence/dq/dq_report_<stamp>.json` |
| observability | _(belum ada)_ | — | `make metrics-check` |
| security | `security/tailscale-acl_20261218T091957Z.json` | D2: validasi offline ACL PASS (required allow/deny); live probe hanya `status_only` karena belum ada perangkat `tag:bmip-user` | `.venv/Scripts/python.exe scripts/c3c_acl.py` |
| tests | `tests/b1_offline_20261213T022839Z.json` | B1 offline: 232 test PASS (matcher, silver, dbt offline, API) | `pytest -q` |
| tests | `tests/c2_20261217T010427Z.json` | C2: full offline 277 test PASS, 0 failure/error/skip; `ruff` PASS | `.venv/Scripts/python.exe -m pytest -q` |

## Aturan pembaruan

1. Setiap PR yang mengubah perilaku harus menambah atau memperbarui satu baris
   di tabel ini.
2. Kolom "Cara regenerasi" wajib berisi perintah yang benar-benar berjalan.
3. Jangan menautkan file di `evidence/runtime/` karena tidak ikut ter-commit.
4. Hapus baris yang buktinya sudah tidak relevan; jangan biarkan tautan mati.
