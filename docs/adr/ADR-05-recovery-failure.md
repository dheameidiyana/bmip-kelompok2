# ADR-05: Recovery, backup, dan failure path

- Status: accepted
- Date: 2026-12-22
- Scope: operasional, backup/restore, fault injection

## Konteks

Platform berjalan di empat node lokal tanpa klaim high availability. Kegagalan
yang harus ditangani adalah restart container, kegagalan satu service, korupsi
data yang terdeteksi quality gate, dan kehilangan node. Pemulihan harus dapat
dilakukan dari backup, replay, atau backfill tanpa mengandalkan layanan cloud.

## Keputusan

1. **State yang dipertahankan:** volume MinIO (`minio-data`), PostgreSQL Core
   (`postgres-core-data`, termasuk catalog dan serving), PostgreSQL ML
   (`postgres-ml-data`, Prefect/MLflow/Feast), PostgreSQL governance
   (`postgres-gov-data`), serta artefak model di MinIO. Topik Redpanda tidak
   di-backup karena dapat diputar ulang dari sumber; konfigurasi berada di Git
   dan `.env` lokal.
2. **Backup dan restore:** `scripts/w2d_backup.py` membuat dump/manifest dan
   `scripts/w2d_restore.py` memverifikasi restore. Prosedur dan urutan
   verifikasi ada di `docs/runbooks/` dan `ARCHITECTURE.md` §5.8.
3. **Failure path per komponen:**
   - processor stream mati: jalankan ulang `make stream`, offset yang belum
     di-commit diproses kembali, deduplikasi mencegah bar ganda;
   - MinIO mati: API membaca fallback serving PostgreSQL dengan header
     `X-Data-Stale: true`;
   - PostgreSQL Core mati: API mengembalikan degraded response setelah service
     hidup kembali;
   - data buruk: quality gate critical memblokir publish gold dan record masuk
     karantina;
   - N1 mati: tidak ada failover otomatis; layanan dipulihkan manual dari
     backup/replay atau dengan profil dua/tiga node.
4. **Yang tidak ditoleransi otomatis:** kehilangan N1 (edge, broker, storage,
   query) dan kehilangan broker tanpa replay. Tidak ada klaim HA, automatic
   failover, atau geo-replication.
5. **Verifikasi:** fault injection dijalankan untuk producer, processor, MinIO,
   PostgreSQL, quality gate, clock skew, API replica, circuit breaker, disk,
   dan N2; hasil dan RTO dicatat di `evidence/faults/` dan
   `evidence/recovery/rto.csv`.

## Alternatif dan trade-off

| Alternatif | Alasan tidak dipilih |
| --- | --- |
| Multi-broker/MinIO cluster | Menambah resource dan kompleksitas di luar kapasitas empat laptop |
| Backup topik Redpanda | Sumber dapat diputar ulang; backup penuh menambah biaya penyimpanan |
| Auto-failover N1 | Memerlukan orkestrasi HA yang tidak tersedia pada Docker Compose lokal |

Konsekuensi: RTO bergantung pada manual intervention. Beberapa skenario
fault (circuit breaker, disk fill, N2 sebagai host terpisah) berstatus PARTIAL
dan harus ditulis sebagai keterbatasan, bukan PASS. N1 tetap SPOF yang
terdokumentasi.

## Bukti implementasi

- `evidence/recovery/rto.csv` — ringkasan RTO dan status tiap skenario.
- `evidence/faults/C3D_processor_20261218T114405Z.json` — recovery 110,88 detik,
  lag 0, tanpa missing ID.
- `evidence/faults/C3D_minio_20261218T120110Z.json` — fallback serving.
- `evidence/faults/C3D_dq_20261218T114926Z.json` — critical gate memblokir dan
  mengarantina data buruk.
- `docs/runbooks/alert-stream-freshness.md`,
  `docs/runbooks/alert-job-failure.md`, `docs/runbooks/node-profiles.md`.
