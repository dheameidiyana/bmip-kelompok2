# Handoff C3-D - BMIP

| Field | Value |
| --- | --- |
| Status | C3-D PASS locally; PR/review and final tags remain |
| Commit | `0090b81` plus final evidence close-out |
| Owner | Lois |
| Date | 2026-11-30 |
| Branch | `slot/c3-d-lois` |

## Ringkasan

C3-D menutup gap C3-C: Loki/Promtail runtime, Prefect deployment, docs route,
screenshot PNG, live Tailscale ACL, dan T-25 clean-clone final. Semua evidence
utama sudah ada dan `doctor`/`quality`/`e2e-smoke` PASS.

## Yang sudah selesai

- Live Tailscale ACL: `nixia` (`tag:bmip-user`) + laptop (`tag:bmip-n1`);
  443 allow, 8000/5432 deny.
  - `evidence/security/tailscale-status_20261129T121252Z.json`
  - `evidence/security/tailscale-acl_20261129T121152Z.json`
- Loki/Promtail runtime: `evidence/logs/loki_20261128T035618Z.json`.
- Prefect `compact_iceberg` terdaftar, schedule 01:00 UTC:
  `evidence/deploy/prefect-deploy_20261128T033528Z_53fe04a.json`.
- Docs route Traefik: `evidence/deploy/docs-route-c3d_20261128T034436Z.json`.
- Screenshot catalog/docs/dashboard:
  `evidence/deploy/*-c3d_20261128T034206Z.png`.
- T-25 final clean clone:
  - `evidence/deploy/clean-clone-final_20261129T200208Z.md`
  - `evidence/deploy/clean-clone-final_20261129T200208Z.log`
  - `evidence/deploy/clean-clone-final-health_20261129T200208Z.md`
  - `evidence/e2e/SMOKE-T25-final_20261129T200208Z.txt`
  - `evidence/dq/dq_report-T25-final_20261129T200208Z.json`
  - `evidence/stream/T25-stream-final_20261129T200208Z.log`
  - `evidence/deploy/*-c3d_20261129T200006Z.png`

## Temuan T-25 / deviasi

1. `make` tidak terpasang di mesin uji; perintah Python/Compose ekuivalen
   dipakai. Ini sudah dicatat di `docs/install.md`.
2. Clean clone membutuhkan overlay `deploy/compose.ml.yml`; tanpa MLflow
   container API menunggu `mlflow:5000` dan unhealthy.
3. Volume baru membutuhkan `minio-init` + `lakekeeper-bootstrap`. Koreksi
   2026-11-30: `Makefile` sebenarnya sudah menjalankan keduanya; klaim lama
   bahwa target `bootstrap` hanya menjalankan `minio-init` tidak akurat.
4. `c3a_roles` harus dijalankan setelah `gold`/`serving` membuat schema
   `serving`, lalu `api-2` direcreate. Sebelum itu `api-2` unhealthy.
5. Stream pertama terkena timeout shell 30 menit setelah 137.000 event; run
   kedua menyelesaikan 31.156 event, final lag 0.

## Kondisi akhir

- Clean project `bmip-t25-c3d` sudah di-`down -v` (volume bersih dihapus).
- Stack developer utama sudah dihidupkan kembali (26 container).
- Evidence/docs T-25 sudah di-commit pada `0090b81`; working tree bersih setelah
  dua baris alert organik dikembalikan ke versi ter-track.
- `make evidence-check --check` PASS: 342 files, 0 broken links, 0 untracked.

## Belum selesai / pemilik berikutnya

- Push branch dan PR dilakukan oleh pemilik repo (bukan Lois/openCode).
- PR 1: `slot/c3-d-lois` -> `slot/c3-c-vio`; PR 2: `slot/c3-c-vio` ->
  `origin/dev`.
- Tag `c3-c-ok`, `c3-d-ok`, dan retag `v1.0-demo` setelah review.
- `v1.0-demo` saat ini masih menunjuk `53fe04a`, belum commit final.
- T-42 tetap PARTIAL: cold-cache belum diukur, ML champion/registry kosong,
  training butuh minimal tiga event date. GX official tidak diklaim; retention
  produksi tetap dry-run.
