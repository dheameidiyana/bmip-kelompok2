# Compliance and Evidence Index

| Field | Value |
| --- | --- |
| Status | C3-D sweep, B1-B4 benchmark, 10-fault matrix, source clean clone, and rehearsal complete; tag pending |
| Commit | `b1b5dce` plus working-tree C3-D evidence |
| Owner | Lois |
| Last updated | 2026-11-28 |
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
| F-09 | Orkestrasi Prefect | [`../deploy/prefect-gold_20261113T2229_3742fe9.json`](../deploy/prefect-gold_20261113T2229_3742fe9.json), [`../deploy/prefect_w2a_20261118T155105_afa8617.json`](../deploy/prefect_w2a_20261118T155105_afa8617.json) | PASS |
| F-10 | MinIO, Iceberg, Lakekeeper | [`../storage/T31.txt`](../storage/T31.txt), [`../storage/T32.json`](../storage/T32.json), [`../storage/T33.json`](../storage/T33.json) | PASS |
| F-11 | Query API minimal sepuluh endpoint | [`../api/smoke_20261114T0239.txt`](../api/smoke_20261114T0239.txt), [`../api/routes_20261114T0239.txt`](../api/routes_20261114T0239.txt) | PASS |
| F-12 | Serving dan query rentang | [`../serving/loader-idempotence_20261114T0239.json`](../serving/loader-idempotence_20261114T0239.json), [`../api/T34.json`](../api/T34.json) | PASS |
| F-13 | Dashboard Streamlit dan Grafana | [`../dashboards/streamlit_20261114T0405.png`](../dashboards/streamlit_20261114T0405.png), [`../dashboards/grafana-pipeline_20261120T0324_c9ef99a.png`](../dashboards/grafana-pipeline_20261120T0324_c9ef99a.png) | PASS untuk visualisasi; prediksi kosong saat registry kosong |
| F-14 | Analisis sentimen | [`../tests/T10.txt`](../tests/T10.txt), [`../dq/mart-counts_20261113T2223.csv`](../dq/mart-counts_20261113T2223.csv) | PASS |
| F-15 | Training, registry, inference, drift | [`../ml/train_20261118T143530Z.json`](../ml/train_20261118T143530Z.json), [`../ml/registry-metadata_20261118T154807Z.json`](../ml/registry-metadata_20261118T154807Z.json), [`../ml/T20.txt`](../ml/T20.txt), [`../ml/T21.json`](../ml/T21.json), [`../ml/drift_20261118T092731Z.json`](../ml/drift_20261118T092731Z.json) | PARTIAL: registry kosong saat freeze dan retrain sekarang gagal karena dua event date berlabel |
| F-16 | Metrics, logs, alerting | [`../observability/CP1_20261120T0323_c9ef99a.json`](../observability/CP1_20261120T0323_c9ef99a.json), [`../alerts/CP2_20261120T0323_c9ef99a.json`](../alerts/CP2_20261120T0323_c9ef99a.json), [`../alerts/T39_20261120T0304_e5369f6.md`](../alerts/T39_20261120T0304_e5369f6.md) | PASS |
| F-17 | Security, RBAC, TLS, scan | [`../security/api-401.txt`](../security/api-401.txt), [`../security/rbac-matrix.md`](../security/rbac-matrix.md), [`../security/tls.txt`](../security/tls.txt), [`../security/gitleaks.txt`](../security/gitleaks.txt), [`../security/pii-scan.txt`](../security/pii-scan.txt) | PASS |
| F-18 | Catalog, lineage, governance | [`../catalog/CP2_20261121T101633.md`](../catalog/CP2_20261121T101633.md), [`../lineage/CP1_20261121T101507.md`](../lineage/CP1_20261121T101507.md), [`../lineage/T30.md`](../lineage/T30.md) | PASS |
| F-19 | Recovery, fault, benchmark | [`../recovery/T19.txt`](../recovery/T19.txt), [`../recovery/T40.json`](../recovery/T40.json), [`../recovery/rto.csv`](../recovery/rto.csv), [`../benchmark/matrix_c3d_20261128T005603Z.csv`](../benchmark/matrix_c3d_20261128T005603Z.csv) | PASS/partial: 10 fault rows (8 PASS, 2 PARTIAL); benchmark B1-B4 with live-data ML partial |
| F-20 | Dokumentasi, evidence, demo | [`../README.md`](../README.md), [`index.md`](index.md), [`../../docs/spec-mapping.md`](../../docs/spec-mapping.md) | PARTIAL: clean clone dan final C3-D belum |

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
| T-42 | [`../benchmark/matrix_c3d_20261128T005603Z.csv`](../benchmark/matrix_c3d_20261128T005603Z.csv) | PARTIAL: B1-B4 complete; live DQ/training/inference blocked by sparse gold and no champion |
| T-25 | [`../deploy/clean-clone.log`](../deploy/clean-clone.log) | PASS with documented deviations (stack, catalog, dashboard, API) |
| T-16 | [`../tests/T16.txt`](../tests/T16.txt) | PASS (15 + 15 requests to two replicas) |
| T-17 | [`../tests/T17.txt`](../tests/T17.txt) | PASS (0 5xx with `api-2` stopped) |
| T-18 | [`../tests/T18.txt`](../tests/T18.txt) | PASS (latency -> circuit 503 -> recovery) |
| TRIVY | [`../security/trivy.txt`](../security/trivy.txt) | PASS (0 HIGH/CRITICAL) |
| RATE | [`../security/rate-limit.txt`](../security/rate-limit.txt) | PASS (200 + 429) |
| TLS | [`../security/tls-c3a.txt`](../security/tls-c3a.txt) | PASS (TLS + HSTS) |
| AUDIT | [`../security/audit.csv`](../security/audit.csv) | PASS (100 rows) |

## 3. Known dead-link policy

`make evidence-check` and CI now fail when a linked file is missing or when an
evidence file is untracked. This index was last verified on 2026-11-25. Rows
marked `pending` intentionally point to files that do not exist yet and must be
updated before the final C3-D freeze.

## 4. C3-C

| ID | Evidence | Status |
| --- | --- | --- |
| CP1 nodes | [`../deploy/compose-3node.yml`](../deploy/compose-3node.yml), [`../deploy/compose-4node.yml`](../deploy/compose-4node.yml) | PASS |
| CP1 live | [`../deploy/two-node-live_20261127T165614Z.json`](../deploy/two-node-live_20261127T165614Z.json) | PASS for N1+N2 services on one host |
| CP1 e2e | [`../e2e/SMOKE-W1A_20261127T1833_8d1f7c3.txt`](../e2e/SMOKE-W1A_20261127T1833_8d1f7c3.txt) | PASS |
| CP1 ACL | [`../security/tailscale-acl_20261127T092149Z.json`](../security/tailscale-acl_20261127T092149Z.json) | PASS offline; live test deferred to C3-D joint work (`NeedsLogin`) |
| CP1 logs | `deploy/observability/loki.yml`, `deploy/observability/promtail.yml` | PARTIAL: Docker Hub image pull timed out |
| CP2 catalog | [`../catalog/migration_20261127T121956Z.json`](../catalog/migration_20261127T121956Z.json) | PASS |
| CP2 governance | [`../catalog/governance_20261127T123615Z.json`](../catalog/governance_20261127T123615Z.json), [`../catalog/metadata-test_20261127T123931Z.txt`](../catalog/metadata-test_20261127T123931Z.txt) | PASS |
| CP2 views | [`../catalog/search_20261127T124116Z.txt`](../catalog/search_20261127T124116Z.txt), [`../catalog/views_20261127T124116Z.json`](../catalog/views_20261127T124116Z.json) | PASS |
| CP3 docs | [`../deploy/docs-hosting_20261127T132119Z.json`](../deploy/docs-hosting_20261127T132119Z.json) | PASS |
| CP3 docs S3 | [`../deploy/docs-hosting_20261127T185821Z.json`](../deploy/docs-hosting_20261127T185821Z.json) | PASS; 9 keys uploaded |
| CP3 lifecycle | [`../storage/compaction_20261127T155958Z.json`](../storage/compaction_20261127T155958Z.json), [`../storage/retention_20261127T155958Z.txt`](../storage/retention_20261127T155958Z.txt) | PASS; compaction no-op (one file per partition) |
| CP3 orphans | [`../storage/orphans_20261127T195321Z.json`](../storage/orphans_20261127T195321Z.json), [`../storage/orphans_20261127T195612Z.json`](../storage/orphans_20261127T195612Z.json) | PASS; 106 files deleted, 0 left |
| CP3 prefect | [`../storage/prefect-compact-iceberg_20261127T185626Z.json`](../storage/prefect-compact-iceberg_20261127T185626Z.json) | PASS; flow Completed |
| F-17 note | ACL live check | PARTIAL until C3-D logs in to Tailscale with Vio |
| F-18 note | catalog governance | PASS for register/change/deprecate/delete + metadata test |

C3-D must add the Loki runtime evidence after pulling the images; until then this
section does not claim it. The live ACL test is joint C3-D/C3-C work because the
ACL context sits with Vio. PNG screenshots remain missing.

## 5. C3-D close-out

| ID | Evidence | Status |
| --- | --- | --- |
| CP1 runtime | [`../deploy/health_20261128T0045_b1b5dce.md`](../deploy/health_20261128T0045_b1b5dce.md) | PASS: dev stack plus `api-2`, MLflow, dashboard |
| DQ-01..DQ-08 | [`../dq/dq_report_c3d_20261128T004354Z.json`](../dq/dq_report_c3d_20261128T004354Z.json) | PASS: 8/8 cases, baseline 7 suites green |
| QUARANTINE | [`../dq/quarantine_c3d_20261128T004354Z.jsonl`](../dq/quarantine_c3d_20261128T004354Z.jsonl) | PASS: schema, ohlc, label-leakage records |
| T-01..T-42 | [`../tests/C3D_sweep_20261128T005958Z.json`](../tests/C3D_sweep_20261128T005958Z.json) | 41 PASS, 1 PARTIAL (T-42 benchmark) |
| T-41 | [`../tests/coverage_c3d_20261128T004717Z.json`](../tests/coverage_c3d_20261128T004717Z.json) | PASS: 216 tests, 47.65% |
| T-23 | [`../lineage/T23.png`](../lineage/T23.png) | PASS: W2-C screenshot at canonical path |
| T-37 | [`../dashboard/reconciliation.json`](../dashboard/reconciliation.json) | PASS: 42 keys, 0 mismatches |
| T-39 | [`../alerts/T39.md`](../alerts/T39.md) | PASS: W2-B drill pointer |
| T-42 | [`../benchmark/matrix_c3d_20261128T005603Z.csv`](../benchmark/matrix_c3d_20261128T005603Z.csv) | PARTIAL: B1/B3/B4 measured; dq/training/inference limited by live data/model |
| FAULT-01..10 | [`../recovery/rto.csv`](../recovery/rto.csv), [`../faults/`](../faults/) | 8 PASS, 2 PARTIAL: disk fill skipped, N2 simulated by MLflow |
| T-25 | [`../deploy/clean-clone-c3d_20261128T015306Z.md`](../deploy/clean-clone-c3d_20261128T015306Z.md) | PASS (source/tests/config); full fresh-volume rebuild remains documented from W2-D |
| REHEARSAL | [`../deploy/rehearsal_20261128T015340Z.md`](../deploy/rehearsal_20261128T015340Z.md) | PASS with two gaps: no champion, catalog UI not running |

Still pending for CP3: Loki runtime and live Tailscale ACL. The C3-D source/test
clean clone and rehearsal are recorded; the full fresh-volume rebuild remains
documented from W2-D.



