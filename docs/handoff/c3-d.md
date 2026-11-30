# Handoff C3-D - BMIP

| Field | Value |
| --- | --- |
| Status | C3-D PASS; merged to `dev` 2026-11-30; CI green; tags `c3-d-ok` + `v1.0-demo` dibuat; review approval PR #5 masih diminta |
| Commit | `a452725` (merge PR #5) + manifest commit; tag `v1.0-demo` |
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

## Penutupan 2026-11-30

- CI merah di semua branch C3 karena satu false positive gitleaks: kata
  Indonesia `dilengkapi:` di `docs/handoff/c3-b.md` dibaca sebagai API key.
  Diperbaiki dengan allowlist path+regex di `.gitleaks.toml`, reword baris
  handoff, dan refresh `evidence/security/gitleaks.txt`.
- `dev` belum menerima C3-B/C/D. Merge `dev` -> `slot/c3-d-lois` bersih;
  perbaikan `libzstd1` dan evidence C3-A terbaru tetap terbawa.
- MLflow 3.18 menolak model sklearn tanpa `skops_trusted_types` dan menolak
  deserialisasi tanpa `MLFLOW_ALLOW_MODEL_CODE_EXECUTION=true`. Keduanya
  ditambahkan di `scripts/w2a_train.py` dan `deploy/compose.ml.yml`.
- T-42 ditutup dengan run 2026-11-30:
  `evidence/benchmark/closeout_20261130T0715/matrix.csv` (DQ, training,
  inference, API, cAdvisor) dan
  `evidence/benchmark/cold-cache_20261130T071931Z.json`.
  Inference 100/100 `ok`, training 46 s, DQ 41 s tanpa critical.
- Cold cache diukur dengan restart container `bmip-api-1` (12,4 s); OS page
  cache tidak di-flush, jadi angka ini adalah cold process cache.
- B1 probe: 12 small file -> 1 file, 12 baris tetap utuh, 491 ms
  (`evidence/benchmark/b1-compaction-probe_20261130T074543Z.json`). Ini
  membuktikan jalur rewrite; target 128 MB belum tercapai di probe kecil.
- B2 probe: 10 partisi x 5.000 baris; full scan 97 ms vs pruned 31 ms (3,1x),
  5.000 baris dikembalikan
  (`evidence/benchmark/b2-partition-probe_20261130T074543Z.json`).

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
- Stack developer utama sudah dihidupkan kembali (23 container; Loki/Promtail/
  docs profile tidak dinyalakan untuk close-out ini).
- Evidence/docs T-25 sudah di-commit pada `0090b81`; working tree bersih setelah
  dua baris alert organik dikembalikan ke versi ter-track.
- `make evidence-check --check` PASS: 350 files, 0 broken links, 0 untracked.

## Sisa partial yang tercatat

- Dua fault row tetap PARTIAL: disk fill sengaja tidak dijalankan (destruktif)
  dan N2 disimulasikan oleh MLflow di satu host.
- B1 membuktikan rewrite 12->1 file, tetapi target 128 MB belum tercapai pada
  probe kecil.
- Retention produksi tetap dry-run; delete path dibuktikan di fixture.
- GX Data Docs tetap static renderer; official GX tidak diklaim.
- Live champion accept/archive tetap deferred; jalur reject/accept dibuktikan
  fixture dan T-21.
- `Spek.md` tidak ada; F-01..F-20 adalah rekonstruksi yang didokumentasikan.
- Cold-cache adalah cold process cache; OS page cache tidak di-flush.
- Review approval PR #5 sudah diminta ke Dhea/Vio/Lois tetapi belum masuk
  saat freeze; ini satu-satunya item DoD §3.1 yang belum tertutup.
