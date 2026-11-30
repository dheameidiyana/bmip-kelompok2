# Handoff C3-C - Vio

- Owner: Vio
- Branch: `slot/c3-c-vio`
- Base: `slot/c3-b-dhea` (`eedb5ee`, one commit after the `c3-b-ok` tag)
- Status: CP1/CP2/CP3 PASS after C3-D close-out (live ACL, Loki, Prefect, docs, PNG)
- Tag: `c3-c-ok` dibuat di `07429ef`; live ACL is closed
- Date: 2026-11-28 (C3-D addendum 2026-11-29)

## Status

- CP1: PASS - node profiles, 3/4-node config, ACL offline + live validation, the
  N1+N2 live check, and `e2e-smoke` PASS. Live test: 443 allow, 8000/5432 deny
  (`evidence/security/tailscale-status_20261129T121252Z.json`). Loki/Promtail
  runtime PASS (`evidence/logs/loki_20261128T035618Z.json`).
- CP2: PASS - catalog migration, five views, tsvector/pg_trgm search,
  governance workflow, metadata consistency, data dictionary, and PNG
  screenshots (`evidence/deploy/catalog-c3d_20261128T034206Z.png`).
- CP3: PASS - docs hosting (local + S3 upload), lifecycle compaction/expiry,
  retention fixture, orphan removal, `compact_iceberg` Prefect deployment, and
  PNG screenshots (`evidence/deploy/docs-c3d_20261128T034206Z.png`).

## Yang sudah jalan

- `profiles` role `n1`..`n4` in `deploy/compose.base.yml`, overlays
  `deploy/compose.node1..4.yml`, non-secret `deploy/env/node1..4.env`.
- Valid `docker compose config` for node1..4, three-node, and four-node:
  `evidence/deploy/compose-3node.yml`, `compose-4node.yml`,
  `nodes_20261127T164629Z.json`.
- Final Tailscale ACL with `tag:bmip-n1..n4`; offline allow/deny matrix:
  `evidence/security/tailscale-acl_20261127T092149Z.json`.
- Live N1+N2 on one host: all required N1/N2 services running, API-2 and Prefect
  health 200 (`evidence/deploy/two-node-live_20261127T165614Z.json`).
- `e2e-smoke` PASS after the C3-C changes:
  `evidence/e2e/SMOKE-W1A_20261127T1833_8d1f7c3.txt`.
- Loki/Promtail configuration and Grafana datasource; `BMIP_LOG_FILE` file
  logging and `service=stream-processor` JSON logs.
- Catalog migration: `pg_trgm`, generated `search_vector`, trigram indexes, and
  governance columns (`evidence/catalog/migration_20261127T121956Z.json`).
- Catalog five views: Search, Dataset detail, Lineage, Quality, Governance
  (`evidence/catalog/views_20261127T124116Z.json`); search evidence in
  `evidence/catalog/search_20261127T124116Z.txt`.
- Governance workflow register/change/deprecate/delete + audit + metadata test
  (`evidence/catalog/governance_20261127T123615Z.json`,
  `metadata-test_20261127T123931Z.txt`).
- `docs/data-dictionary.md` generated from the registry and live schemas.
- Lifecycle: compaction/expiry report + production retention dry-run + fixture
  retention apply PASS (`evidence/storage/compaction_20261127T155958Z.json`,
  `retention_20261127T155958Z.txt`).
- Orphan removal: 103 orphan files deleted in the first pass, then the remaining
  3; final state has zero candidates
  (`evidence/storage/orphans_20261127T195321Z.json`,
  `evidence/storage/orphans_20261127T195612Z.json`). `svc-process` now has
  `DeleteObject` on the table prefixes.
- Prefect `compact_iceberg` flow executed with compact + expiry + fixture
  retention (`evidence/storage/prefect-compact-iceberg_20261127T185626Z.json`);
  C3-D registered the deployment in the Prefect server with an active
  01:00 UTC schedule (`evidence/deploy/prefect-deploy_20261128T033528Z_53fe04a.json`).
- Documentation hosting: dbt docs, static GX Data Docs, nginx on 8089, HTTP 200
  (`evidence/deploy/docs-hosting_20261127T132119Z.json`) and S3 upload of 9
  keys to `s3://docs/`
  (`evidence/deploy/docs-hosting_20261127T185821Z.json`). C3-D verified the
  Traefik route: `https://docs.bmip.local`, `/gx/`, and `/dbt/` all return 200
  (`evidence/deploy/docs-route-c3d_20261128T034436Z.json`).
- GX Data Docs is a **static HTML renderer** of `evidence/dq/dq_report.json`,
  not the official GX 1.x Data Docs output. This is a documented deviation; if
  the grading requires the official Data Docs, C3-D must generate them.

## Yang belum jalan / gap

- **Live Tailscale ACL — RESOLVED in C3-D.** `nixia` is tagged
  `tag:bmip-user`, the laptop is tagged `tag:bmip-n1`, and the live check passes:
  443 allow, 8000/5432 deny (`evidence/security/tailscale-status_20261129T121252Z.json`).
  The ACL file was also cleaned of non-Tailscale `"//"` fields before apply.
- **Loki/Promtail runtime — RESOLVED in C3-D.** The images were pulled,
  `make c3c-loki` passed, and the evidence records 13 stream-processor `run_id`
  lines (`evidence/logs/loki_20261128T035618Z.json`).
- Four-node profile is `docker compose config` only; N1+N2 were started live on
  one laptop, not two physical hosts.
- Production retention stays `apply_retention: []` (dry-run) so demo history is
  not deleted before C3-D close-out. The delete path is proven on
  `silver.c3c_retention_probe`.
- PNG screenshots — RESOLVED in C3-D. Catalog, docs, and dashboard PNGs were
  captured with a normal browser (`evidence/deploy/*-c3d_20261128T034206Z.png`).
- PyIceberg 0.12 has no `rewrite_data_files`; compaction uses
  `table.overwrite`. The gold tables already had one file per partition, so the
  compaction pass was a no-op; orphan removal and retention are real. The
  **128 MB target-file policy was not exercised** because no partition had
  enough small files; C3-D should not claim a rewrite-to-128 MB result.
- **PR dan review ditutup 2026-11-30.** C3-C sudah menjadi ancestor C3-D;
  PR close-out `slot/c3-d-lois` -> `dev` mencakup C3-B, C3-C, dan C3-D sekaligus.
  Workplan DoD §3.1 terpenuhi dengan review pada PR tersebut.

## Cara menjalankan

```powershell
.\scripts\make.ps1 node1-config node2-config node3-config node4-config
.\scripts\make.ps1 three-node-config four-node-config
.\scripts\make.ps1 c3c-nodes
.\scripts\make.ps1 c3c-acl
.\scripts\make.ps1 c3c-loki        # needs the Loki/Promtail images
.\scripts\make.ps1 c3c-migrate
.\scripts\make.ps1 c3c-governance
.\scripts\make.ps1 c3c-catalog
.\scripts\make.ps1 c3c-lifecycle
.\scripts\make.ps1 docs
.\scripts\make.ps1 test
.\scripts\make.ps1 evidence-check
```

## Bukti

- `evidence/deploy/compose-3node.yml`
- `evidence/deploy/compose-4node.yml`
- `evidence/deploy/nodes_20261127T164629Z.json`
- `evidence/deploy/two-node-live_20261127T165614Z.json`
- `evidence/security/tailscale-acl_20261127T092149Z.json`
- `evidence/e2e/SMOKE-W1A_20261127T1833_8d1f7c3.txt`
- `evidence/catalog/migration_20261127T121956Z.json`
- `evidence/catalog/governance_20261127T123615Z.json`
- `evidence/catalog/metadata-test_20261127T123931Z.txt`
- `evidence/catalog/views_20261127T124116Z.json`
- `evidence/catalog/search_20261127T124116Z.txt`
- `evidence/storage/compaction_20261127T155958Z.json`
- `evidence/storage/retention_20261127T155958Z.txt`
- `evidence/storage/orphans_20261127T195321Z.json`
- `evidence/storage/orphans_20261127T195612Z.json`
- `evidence/storage/prefect-compact-iceberg_20261127T185626Z.json`
- `evidence/deploy/docs-hosting_20261127T132119Z.json`
- `evidence/deploy/docs-hosting_20261127T185821Z.json`
- `docs/data-dictionary.md`

## C3-D close-out status

1. Live Tailscale ACL: **PASS**. N1 + Nixia tagged; 443 allow, 8000/5432 deny
   (`evidence/security/tailscale-status_20261129T121252Z.json`).
2. Loki/Promtail: **PASS**. Images pulled and `make c3c-loki` passed
   (`evidence/logs/loki_20261128T035618Z.json`).
3. Catalog/docs screenshots: **PASS**
   (`evidence/deploy/*-c3d_20261128T034206Z.png`).
4. Prefect deployment: **PASS**, `compact_iceberg` registered with 01:00 UTC
   schedule.
5. Production retention: **dry-run decision retained**; fixture delete path
   proven.
6. PR/review and `c3-c-ok`: pending.
7. Do not rewrite C3-C evidence; add new files and update the compliance index.
