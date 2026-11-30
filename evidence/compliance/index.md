# Compliance and Evidence Index

| Field | Value |
| --- | --- |
| Status | C3-D PASS; PR, merge, CI, and final tags completed 2026-11-30 |
| Commit | `a452725` (merge PR #5) + manifest + B1/B2 probes; tag `v1.0-demo` |
| Owner | Lois |
| Last updated | 2026-11-30 |
| Mapping detail | [`../../docs/spec-mapping.md`](../../docs/spec-mapping.md) |

> `Spek.md` tidak ada di repository. ID F-01..F-20 di sini mengikuti
> rekonstruksi di `docs/spec-mapping.md`; baris yang tidak pasti ditandai
> `partial`. Setiap link di bawah menunjuk file yang ada saat index ditulis.

## 1. Functional requirements

| ID | Requirement | Evidence | Status |
| --- | --- | --- | --- |
| F-01 | Dua sumber batch dan stream | [`../ingestion/counts_20261111T1405.csv`](../ingestion/counts_20261111T1405.csv), [`../e2e/M1_20261120T0323.txt`](../e2e/M1_20261120T0323.txt) | PASS |
| F-02 | Kontrak data, event time, ID unik | [`../tests/T01.json`](../tests/T01.json), [`../tests/T02.json`](../tests/T02.json) | PASS |
| F-03 | Ingestion batch, replay, backfill | [`../ingestion/replay_20261111T1405.txt`](../ingestion/replay_20261111T1405.txt), [`../batch/T26.json`](../batch/T26.json) | PASS |
| F-04 | Stream market, offset, restart, DLQ | [`../stream/CP1_20261113T0003.json`](../stream/CP1_20261113T0003.json), [`../stream/T28.txt`](../stream/T28.txt), [`../stream/T29.json`](../stream/T29.json) | PASS |
| F-05 | Bronze dan replay idempoten | [`../ingestion/counts_20261111T1405.csv`](../ingestion/counts_20261111T1405.csv), [`../e2e/SMOKE-W1A_20261120T0150_ee4c8bf.txt`](../e2e/SMOKE-W1A_20261120T0150_ee4c8bf.txt) | PASS |
| F-06 | Silver, deduplikasi, freshness | [`../tests/T03.txt`](../tests/T03.txt), [`../tests/T24.txt`](../tests/T24.txt) | PASS |
| F-07 | Tiga gold mart | [`../dq/mart-counts_20261113T2223.csv`](../dq/mart-counts_20261113T2223.csv), [`../dbt/docs_20261113T2230.txt`](../dbt/docs_20261113T2230.txt) | PASS |
| F-08 | DQ GX, severity, quarantine | [`../dq/dq_report.json`](../dq/dq_report.json), [`../dq/dq_report_c3d_20261128T004354Z.json`](../dq/dq_report_c3d_20261128T004354Z.json), [`../tests/T11.txt`](../tests/T11.txt), [`../tests/T12.txt`](../tests/T12.txt) | PASS: DQ-01..08 8/8 sesuai harapan; snapshot live gold tetap sparse dan dicatat |
| F-09 | Orkestrasi Prefect | [`../deploy/prefect-gold_20261113T2229_3742fe9.json`](../deploy/prefect-gold_20261113T2229_3742fe9.json), [`../deploy/prefect_w2a_20261118T155105_afa8617.json`](../deploy/prefect_w2a_20261118T155105_afa8617.json), [`../deploy/prefect-deploy_20261128T033528Z_53fe04a.json`](../deploy/prefect-deploy_20261128T033528Z_53fe04a.json) | PASS: `compact_iceberg` registered with active 01:00 UTC schedule |
| F-10 | MinIO, Iceberg, Lakekeeper | [`../storage/T31.txt`](../storage/T31.txt), [`../storage/T32.json`](../storage/T32.json), [`../storage/T33.json`](../storage/T33.json) | PASS |
| F-11 | Query API minimal sepuluh endpoint | [`../api/smoke_20261114T0239.txt`](../api/smoke_20261114T0239.txt), [`../api/routes_20261114T0239.txt`](../api/routes_20261114T0239.txt) | PASS |
| F-12 | Serving dan query rentang | [`../serving/loader-idempotence_20261114T0239.json`](../serving/loader-idempotence_20261114T0239.json), [`../api/T34.json`](../api/T34.json) | PASS |
| F-13 | Dashboard Streamlit dan Grafana | [`../dashboards/streamlit_20261114T0405.png`](../dashboards/streamlit_20261114T0405.png), [`../dashboards/grafana-pipeline_20261120T0324_c9ef99a.png`](../dashboards/grafana-pipeline_20261120T0324_c9ef99a.png) | PASS untuk visualisasi; prediksi kosong saat registry kosong |
| F-14 | Analisis sentimen | [`../tests/T10.txt`](../tests/T10.txt), [`../dq/mart-counts_20261113T2223.csv`](../dq/mart-counts_20261113T2223.csv) | PASS |
| F-15 | Training, registry, inference, drift | [`../ml/T20.txt`](../ml/T20.txt), [`../ml/T21.json`](../ml/T21.json), [`../ml/feast-apply_20261126T165830Z.txt`](../ml/feast-apply_20261126T165830Z.txt), [`../ml/feature-age_20261126T230427Z.json`](../ml/feature-age_20261126T230427Z.json), [`../ml/drift_20261126T222406Z.json`](../ml/drift_20261126T222406Z.json), [`../benchmark/closeout_20261130T0715/matrix.csv`](../benchmark/closeout_20261130T0715/matrix.csv) | PASS (C3-B + closeout): Feast materialized, champion registered, T-20/T-21 PASS, drift retrain, inference `ok`; live accept/archive deferred, clean-clone registry empty by design |
| F-16 | Metrics, logs, alerting | [`../observability/CP1_20261120T0323_c9ef99a.json`](../observability/CP1_20261120T0323_c9ef99a.json), [`../alerts/CP2_20261120T0323_c9ef99a.json`](../alerts/CP2_20261120T0323_c9ef99a.json), [`../alerts/T39_20261120T0304_e5369f6.md`](../alerts/T39_20261120T0304_e5369f6.md), [`../logs/loki_20261128T035618Z.json`](../logs/loki_20261128T035618Z.json) | PASS: Loki labels and stream-processor run_id query |
| F-17 | Security, RBAC, TLS, scan | [`../security/api-401.txt`](../security/api-401.txt), [`../security/rbac-matrix.md`](../security/rbac-matrix.md), [`../security/tls.txt`](../security/tls.txt), [`../security/gitleaks.txt`](../security/gitleaks.txt), [`../security/pii-scan.txt`](../security/pii-scan.txt), [`../security/tailscale-acl_20261129T121152Z.json`](../security/tailscale-acl_20261129T121152Z.json), [`../security/tailscale-status_20261129T121252Z.json`](../security/tailscale-status_20261129T121252Z.json) | PASS: offline + live ACL; 443 allow, 8000/5432 deny |
| F-18 | Catalog, lineage, governance | [`../catalog/CP2_20261121T101633.md`](../catalog/CP2_20261121T101633.md), [`../lineage/CP1_20261121T101507.md`](../lineage/CP1_20261121T101507.md), [`../lineage/T30.md`](../lineage/T30.md) | PASS |
| F-19 | Recovery, fault, benchmark | [`../recovery/T19.txt`](../recovery/T19.txt), [`../recovery/T40.json`](../recovery/T40.json), [`../recovery/rto.csv`](../recovery/rto.csv), [`../benchmark/matrix_c3d_20261128T005603Z.csv`](../benchmark/matrix_c3d_20261128T005603Z.csv), [`../benchmark/closeout_20261130T0715/matrix.csv`](../benchmark/closeout_20261130T0715/matrix.csv), [`../benchmark/cold-cache_20261130T071931Z.json`](../benchmark/cold-cache_20261130T071931Z.json), [`../benchmark/b1-compaction-probe_20261130T074543Z.json`](../benchmark/b1-compaction-probe_20261130T074543Z.json), [`../benchmark/b2-partition-probe_20261130T074543Z.json`](../benchmark/b2-partition-probe_20261130T074543Z.json) | PASS/partial: 8/10 fault rows PASS; disk fill intentionally skipped and N2 simulated (written reasons); B1 probe 12 files -> 1, B2 50k -> 5k rows (3,1x); B1-B4 + throughput PASS; T-42 closeout PASS |
| F-20 | Dokumentasi, evidence, demo | [`../README.md`](../README.md), [`index.md`](index.md), [`../../docs/spec-mapping.md`](../../docs/spec-mapping.md), [`../deploy/rehearsal_20261128T015340Z.md`](../deploy/rehearsal_20261128T015340Z.md), [`../deploy/rehearsal_20261130T0723Z.md`](../deploy/rehearsal_20261130T0723Z.md) | PASS/partial: docs/screenshots/rehearsal/live ACL/PR #5/tag `v1.0-demo` selesai; review approval PR #5 masih diminta (belum ada saat freeze) |

## 2. Test and checkpoint evidence

| ID | Evidence | Status |
| --- | --- | --- |
| CP1 W1-A | [`../deploy/health_20261111T1404_937a0ef.md`](../deploy/health_20261111T1404_937a0ef.md) | PASS |
| CP2 W1-A | [`../tests/CP2_20261113000220.json`](../tests/CP2_20261113000220.json) | PASS |
| T-01 | [`../tests/T01.json`](../tests/T01.json) | PASS |
| T-02 | [`../tests/T02.json`](../tests/T02.json) | PASS |
| T-03 | [`../tests/T03.txt`](../tests/T03.txt) | PASS |
| T-04 | [`../tests/T04.txt`](../tests/T04.txt) | PASS |
| T-05 | [`../replay/T05.txt`](../replay/T05.txt) | PASS |
| T-06 | [`../tests/T06.txt`](../tests/T06.txt) | PASS |
| T-07 | [`../tests/T07.txt`](../tests/T07.txt) | PASS |
| T-08 | [`../tests/T08.txt`](../tests/T08.txt) | PASS |
| T-09 | [`../tests/T09.txt`](../tests/T09.txt) | PASS |
| T-10 | [`../tests/T10.txt`](../tests/T10.txt) | PASS |
| T-11 | [`../tests/T11.txt`](../tests/T11.txt) | PASS |
| T-12 | [`../tests/T12.txt`](../tests/T12.txt) | PASS |
| T-13 | [`../security/api-401.txt`](../security/api-401.txt) | PASS |
| T-14 | [`../tests/T14.txt`](../tests/T14.txt) | PASS |
| T-15 | [`../tests/T15.txt`](../tests/T15.txt) | PASS |
| T-19 | [`../recovery/T19.txt`](../recovery/T19.txt) | PASS |
| T-20 | [`../ml/T20.txt`](../ml/T20.txt) | PASS |
| T-21 | [`../ml/T21.json`](../ml/T21.json) | PASS |
| T-22 | [`../security/pii-scan.txt`](../security/pii-scan.txt) | PASS |
| T-23 | [`../lineage/T23.png`](../lineage/T23.png), [`../lineage/T23.md`](../lineage/T23.md) | PASS |
| T-24 | [`../tests/T24.txt`](../tests/T24.txt) | PASS |
| T-26 | [`../batch/T26.json`](../batch/T26.json) | PASS |
| T-27 | [`../batch/T27.json`](../batch/T27.json) | PASS |
| T-28 | [`../stream/T28.txt`](../stream/T28.txt) | PASS |
| T-29 | [`../stream/T29.json`](../stream/T29.json) | PASS |
| T-30 | [`../lineage/T30.md`](../lineage/T30.md) | PASS |
| T-31 | [`../storage/T31.txt`](../storage/T31.txt) | PASS |
| T-32 | [`../storage/T32.json`](../storage/T32.json) | PASS |
| T-33 | [`../storage/T33.json`](../storage/T33.json) | PASS |
| T-34 | [`../api/T34.json`](../api/T34.json) | PASS |
| T-36 | [`../ml/T36.json`](../ml/T36.json) | PASS for W2-A contract |
| T-37 | [`../dashboard/reconciliation.json`](../dashboard/reconciliation.json) | PASS (42 keys, 0 mismatches) |
| T-38 | [`../security/rbac-matrix.md`](../security/rbac-matrix.md) | PASS |
| T-39 | [`../alerts/T39.md`](../alerts/T39.md) | PASS |
| T-40 | [`../recovery/T40.json`](../recovery/T40.json) | PASS |
| T-41 | [`../tests/coverage_c3d_20261128T004717Z.json`](../tests/coverage_c3d_20261128T004717Z.json), [`../tests/C3D_pytest_20261128T004717Z.txt`](../tests/C3D_pytest_20261128T004717Z.txt) | PASS (47.65%, 216 tests) |
| T-42 | [`../benchmark/matrix_c3d_20261128T005603Z.csv`](../benchmark/matrix_c3d_20261128T005603Z.csv), [`../benchmark/closeout_20261130T0715/matrix.csv`](../benchmark/closeout_20261130T0715/matrix.csv), [`../benchmark/b1-compaction-probe_20261130T074543Z.json`](../benchmark/b1-compaction-probe_20261130T074543Z.json), [`../benchmark/b2-partition-probe_20261130T074543Z.json`](../benchmark/b2-partition-probe_20261130T074543Z.json) | PASS (closeout): B1 probe 12->1 file, B2 50k->5k rows (3,1x), B1-B4 + throughput PASS; DQ/training/inference/API rerun 2026-11-30, inference `ok` 100/100 |
| T-42-COLD | [`../benchmark/cold-cache_20261130T071931Z.json`](../benchmark/cold-cache_20261130T071931Z.json) | PASS: cold process cache after 12.4 s restart; latest 29 ms first vs 31 ms p50 warm, range 95 ms vs 106 ms p50. OS page cache not flushed (documented) |
| T-25 | [`../deploy/clean-clone-final_20261129T200208Z.md`](../deploy/clean-clone-final_20261129T200208Z.md) | PASS with documented deviations (fresh volume, MLflow overlay, bootstrap, stream resume) |
| T-16 | [`../tests/T16.txt`](../tests/T16.txt) | PASS (15 + 15 requests to two replicas) |
| T-17 | [`../tests/T17.txt`](../tests/T17.txt) | PASS (0 5xx with `api-2` stopped) |
| T-18 | [`../tests/T18.txt`](../tests/T18.txt) | PASS (latency -> circuit 503 -> recovery) |
| TRIVY | [`../security/trivy.txt`](../security/trivy.txt) | PASS (0 HIGH/CRITICAL) |
| RATE | [`../security/rate-limit.txt`](../security/rate-limit.txt) | PASS (200 + 429) |
| TLS | [`../security/tls-c3a.txt`](../security/tls-c3a.txt) | PASS (TLS + HSTS) |
| AUDIT | [`../security/audit.csv`](../security/audit.csv) | PASS (100 rows) |

## 3. Known dead-link policy

`make evidence-check` and CI fail when a linked file is missing or when an
evidence file is untracked. This index was last verified on 2026-11-30 after
the close-out. There are no `pending` links. Remaining partials are limited to
two fault rows (disk fill intentionally skipped, N2 simulated by MLflow),
production retention kept dry-run, official GX Data Docs not claimed, and the
B1 probe proves the rewrite path without reaching the 128 MB target-file size;
each has a written reason. The only open process item is the review approval
on PR #5, requested from Dhea/Vio/Lois but not yet submitted at freeze time.

## 4. C3-C

| ID | Evidence | Status |
| --- | --- | --- |
| CP1 nodes | [`../deploy/compose-3node.yml`](../deploy/compose-3node.yml), [`../deploy/compose-4node.yml`](../deploy/compose-4node.yml) | PASS |
| CP1 live | [`../deploy/two-node-live_20261127T165614Z.json`](../deploy/two-node-live_20261127T165614Z.json) | PASS for N1+N2 services on one host |
| CP1 e2e | [`../e2e/SMOKE-W1A_20261127T1833_8d1f7c3.txt`](../e2e/SMOKE-W1A_20261127T1833_8d1f7c3.txt) | PASS |
| CP1 ACL | [`../security/tailscale-acl_20261129T121152Z.json`](../security/tailscale-acl_20261129T121152Z.json), [`../security/tailscale-status_20261129T121252Z.json`](../security/tailscale-status_20261129T121252Z.json) | PASS live: 443 allow, 8000/5432 deny |
| CP1 logs | [`../logs/loki_20261128T035618Z.json`](../logs/loki_20261128T035618Z.json) | PASS: Loki/Promtail pulled, labels + 13 stream-processor lines |
| CP2 catalog | [`../catalog/migration_20261127T121956Z.json`](../catalog/migration_20261127T121956Z.json) | PASS |
| CP2 governance | [`../catalog/governance_20261127T123615Z.json`](../catalog/governance_20261127T123615Z.json), [`../catalog/metadata-test_20261127T123931Z.txt`](../catalog/metadata-test_20261127T123931Z.txt) | PASS |
| CP2 views | [`../catalog/search_20261127T124116Z.txt`](../catalog/search_20261127T124116Z.txt), [`../catalog/views_20261127T124116Z.json`](../catalog/views_20261127T124116Z.json) | PASS |
| CP3 docs | [`../deploy/docs-hosting_20261128T034155Z.json`](../deploy/docs-hosting_20261128T034155Z.json), [`../deploy/docs-route-c3d_20261128T034436Z.json`](../deploy/docs-route-c3d_20261128T034436Z.json), [`../deploy/docs-c3d_20261128T034206Z.png`](../deploy/docs-c3d_20261128T034206Z.png) | PASS: `/`, `/gx/`, `/dbt/` and Traefik `docs.bmip.local` all 200 |
| CP3 docs S3 | [`../deploy/docs-hosting_20261127T185821Z.json`](../deploy/docs-hosting_20261127T185821Z.json) | PASS; 9 keys uploaded |
| CP3 lifecycle | [`../storage/compaction_20261127T155958Z.json`](../storage/compaction_20261127T155958Z.json), [`../storage/retention_20261127T155958Z.txt`](../storage/retention_20261127T155958Z.txt), [`../storage/retention-decision-c3d_20261128T034406Z.md`](../storage/retention-decision-c3d_20261128T034406Z.md), [`../benchmark/b1-compaction-probe_20261130T074543Z.json`](../benchmark/b1-compaction-probe_20261130T074543Z.json) | PASS; gold tables already one file per partition, so the B1 probe forces 12 small files -> 1 rewrite; 128 MB target size still not reached on the tiny probe; production retention kept dry-run |
| CP3 orphans | [`../storage/orphans_20261127T195321Z.json`](../storage/orphans_20261127T195321Z.json), [`../storage/orphans_20261127T195612Z.json`](../storage/orphans_20261127T195612Z.json) | PASS; 106 files deleted, 0 left |
| CP3 prefect | [`../storage/prefect-compact-iceberg_20261127T185626Z.json`](../storage/prefect-compact-iceberg_20261127T185626Z.json), [`../deploy/prefect-deploy_20261128T033528Z_53fe04a.json`](../deploy/prefect-deploy_20261128T033528Z_53fe04a.json) | PASS: flow Completed + deployment registered with active 01:00 UTC schedule |
| F-17 note | ACL live check | PASS; N1 + Nixia tagged, 443 allow, 8000/5432 deny |
| F-18 note | catalog governance | PASS for register/change/deprecate/delete + metadata test |

Loki runtime, Prefect deployment registration, docs Traefik route, and PNG
screenshots are now recorded. The live ACL test remains joint C3-D/C3-C work
because the ACL context sits with Vio.

## 5. C3-D close-out

| ID | Evidence | Status |
| --- | --- | --- |
| CP1 runtime | [`../deploy/health_20261128T0045_b1b5dce.md`](../deploy/health_20261128T0045_b1b5dce.md) | PASS: dev stack plus `api-2`, MLflow, dashboard |
| DQ-01..DQ-08 | [`../dq/dq_report_c3d_20261128T004354Z.json`](../dq/dq_report_c3d_20261128T004354Z.json) | PASS: 8/8 cases, baseline 7 suites green |
| QUARANTINE | [`../dq/quarantine_c3d_20261128T004354Z.jsonl`](../dq/quarantine_c3d_20261128T004354Z.jsonl) | PASS: schema, ohlc, label-leakage records |
| T-01..T-42 | [`../tests/C3D_sweep_20261128T005958Z.json`](../tests/C3D_sweep_20261128T005958Z.json) | Sweep 2026-11-28: 41 PASS, 1 PARTIAL; T-42 ditutup 2026-11-30 (closeout matrix + cold cache) |
| T-41 | [`../tests/coverage_c3d_20261128T004717Z.json`](../tests/coverage_c3d_20261128T004717Z.json) | PASS: 216 tests, 47.65% |
| T-23 | [`../lineage/T23.png`](../lineage/T23.png) | PASS: W2-C screenshot at canonical path |
| T-37 | [`../dashboard/reconciliation.json`](../dashboard/reconciliation.json) | PASS: 42 keys, 0 mismatches |
| T-39 | [`../alerts/T39.md`](../alerts/T39.md) | PASS: W2-B drill pointer |
| T-42 | [`../benchmark/matrix_c3d_20261128T005603Z.csv`](../benchmark/matrix_c3d_20261128T005603Z.csv), [`../benchmark/closeout_20261130T0715/matrix.csv`](../benchmark/closeout_20261130T0715/matrix.csv), [`../benchmark/b1-compaction-probe_20261130T074543Z.json`](../benchmark/b1-compaction-probe_20261130T074543Z.json), [`../benchmark/b2-partition-probe_20261130T074543Z.json`](../benchmark/b2-partition-probe_20261130T074543Z.json) | PASS: B1 probe 12->1 file, B2 50k->5k rows (3,1x), B1/B3/B4 + throughput; DQ/training/inference/API rerun 2026-11-30 (inference 100/100 `ok`) |
| T-42-COLD | [`../benchmark/cold-cache_20261130T071931Z.json`](../benchmark/cold-cache_20261130T071931Z.json) | PASS: cold process cache measured; OS page cache not flushed (documented) |
| T-42-B1 | [`../benchmark/b1-compaction-probe_20261130T074543Z.json`](../benchmark/b1-compaction-probe_20261130T074543Z.json) | PASS: 12 small files -> 1 file, 12 rows preserved, 491 ms; proves the rewrite path (128 MB target not reached on the probe) |
| T-42-B2 | [`../benchmark/b2-partition-probe_20261130T074543Z.json`](../benchmark/b2-partition-probe_20261130T074543Z.json) | PASS: 10 partitions x 5,000 rows; full 97 ms vs pruned 31 ms (3,1x), 5,000 rows returned |
| FAULT-01..10 | [`../recovery/rto.csv`](../recovery/rto.csv), [`../faults/`](../faults/) | 8 PASS, 2 PARTIAL: disk fill skipped, N2 simulated by MLflow |
| T-25 | [`../deploy/clean-clone-final_20261129T200208Z.md`](../deploy/clean-clone-final_20261129T200208Z.md) | PASS: fresh volumes, 168k replay, dashboard/catalog/docs, doctor PASS |
| REHEARSAL | [`../deploy/rehearsal_20261128T015340Z.md`](../deploy/rehearsal_20261128T015340Z.md) | PASS with gaps: champion still empty; catalog UI 8502 is now proven live by T-25 screenshots |
| REHEARSAL-2 | [`../deploy/rehearsal_20261130T0723Z.md`](../deploy/rehearsal_20261130T0723Z.md) | PASS: all live checks 200, champion inference `ok`, dashboard/catalog/Grafana/Prefect healthy; residual gaps listed |
| PREFECT | [`../deploy/prefect-deploy_20261128T033528Z_53fe04a.json`](../deploy/prefect-deploy_20261128T033528Z_53fe04a.json) | PASS: `compact_iceberg` registered, active 01:00 UTC schedule |
| DOCS | [`../deploy/docs-route-c3d_20261128T034436Z.json`](../deploy/docs-route-c3d_20261128T034436Z.json), [`../deploy/docs-hosting_20261128T034155Z.json`](../deploy/docs-hosting_20261128T034155Z.json) | PASS: local and Traefik routes 200; `/gx/`, `/dbt/` 200 |
| SCREENSHOTS | [`../deploy/catalog-c3d_20261128T034206Z.png`](../deploy/catalog-c3d_20261128T034206Z.png), [`../deploy/docs-c3d_20261128T034206Z.png`](../deploy/docs-c3d_20261128T034206Z.png), [`../deploy/dashboard-c3d_20261128T034206Z.png`](../deploy/dashboard-c3d_20261128T034206Z.png) | PASS: catalog (11 datasets), docs index, dashboard non-empty |
| GX-DOCS | [`../dq/gx-docs-decision-c3d_20261128T034406Z.md`](../dq/gx-docs-decision-c3d_20261128T034406Z.md) | PASS (decision): static renderer retained; official GX not claimed |
| RETENTION | [`../storage/retention-decision-c3d_20261128T034406Z.md`](../storage/retention-decision-c3d_20261128T034406Z.md) | PASS (decision): production retention stays dry-run |
| LOKI | [`../logs/loki_20261128T035618Z.json`](../logs/loki_20261128T035618Z.json) | PASS: labels + 13 stream-processor lines with run_id |
| TAILSCALE | [`../security/tailscale-acl_20261129T121152Z.json`](../security/tailscale-acl_20261129T121152Z.json), [`../security/tailscale-status_20261129T121252Z.json`](../security/tailscale-status_20261129T121252Z.json) | PASS: live `nixia`/laptop tags, 443 allow, 8000/5432 deny |

Close-out 2026-11-30: PR #5 merged, tags `v1.0-demo` and `c3-d-ok` created,
and the final evidence set is frozen. Live Tailscale ACL and the T-25
fresh-volume rebuild are PASS. `make evidence-check --check` passes with 350
files, 0 broken links, and 0 untracked evidence. The only remaining process
item is the review approval on PR #5.





