# ADR-02: File format, object store, table format, partition key, dan retensi

- Status: accepted
- Date: 2026-12-22
- Scope: lakehouse dan penyimpanan analitik

## Konteks

Pipeline menghasilkan data medallion (bronze, silver, gold) yang harus dapat
dibaca oleh beberapa engine (PyIceberg, DuckDB/dbt, FastAPI) dan tetap aman
saat rerun atau backfill. Penyimpanan harus berjalan lokal di laptop tanpa
layanan managed cloud.

## Keputusan

1. **Object store:** MinIO sebagai penyimpanan S3-compatible, volume persisten
   `minio-data`, bucket `lakehouse`.
2. **Format file:** Parquet di dalam tabel Apache Iceberg. Iceberg dipilih
   karena mendukung snapshot, schema evolution, partition overwrite, dan time
   travel; file Parquet polos tidak memberikan jaminan transaksi tabel.
3. **Catalog:** Lakekeeper sebagai Iceberg REST catalog dengan metadata di
   PostgreSQL Core. Penulisan data memakai PyIceberg (`BronzeWriter`,
   `SilverWriter`, `GoldWriter`); komputasi batch memakai DuckDB/dbt.
4. **Namespace dan layer:** `bronze` (raw append-only dengan `batch_id`,
   `payload_hash`, `raw_payload`), `silver` (tervalidasi/deduplikasi),
   `gold` (mart agregat), dan `quarantine` (record ditolak).
5. **Partition key:** `event_date` (identity transform) pada tabel utama.
   Grain bisnis ditentukan per tabel, misalnya `(symbol, trade_id)` untuk trade,
   `(symbol, window_start)` untuk OHLCV, dan `(symbol, window_start)` untuk
   `mart_market`/`mart_ml`.
6. **Strategi update:** bronze append dengan guard `batch_id`; silver trade
   append setelah deduplikasi terhadap data existing; OHLCV dan gold
   menggunakan overwrite partisi `event_date`; serving PostgreSQL memakai
   upsert berdasarkan primary key.
7. **Retensi:** topik Redpanda 7 hari; snapshot Iceberg di-expire oleh flow
   `compact_iceberg` harian; laporan retensi dijalankan dalam mode aman
   (dry-run) secara default. Retensi produksi per layer (bronze 14 hari,
   silver 30 hari, gold 90 hari) adalah target konfigurasi yang diterapkan
   bertahap.

## Alternatif dan trade-off

| Alternatif | Alasan tidak dipilih |
| --- | --- |
| Parquet polos | Tidak ada ACID, snapshot, atau overwrite partisi yang aman |
| Delta Lake / Hudi | Dukungan DuckDB/PyIceberg dan REST catalog pada stack ini kurang cocok |
| Spark + Hive Metastore | Terlalu berat untuk empat laptop; JVM menambah konsumsi memori |
| Penyimpanan lokal per service | Tidak dapat dibaca bersama oleh API, ML, dan dbt |

Konsekuensi: semua pembaca harus memahami catalog REST dan kredensial S3;
kompatibilitas versi PyIceberg/DuckDB perlu dijaga. Partition pruning membantu
query rentang, tetapi data kecil membuat klaim speedup harus dibaca sebagai
indikatif. Bukti: `evidence/benchmark/b1-compaction-probe_20261218T113849Z.json`
dan `b2-partition-probe_20261218T113849Z.json`.

## Bukti implementasi

- `deploy/compose.base.yml` — MinIO, PostgreSQL Core, Lakekeeper, volume.
- `src/bmip/ingestion/bronze.py`, `src/bmip/transform/silver.py`,
  `src/bmip/transform/gold.py` — schema, partisi, dan operasi tulis.
- `src/bmip/flows/maintenance.py` dan `src/bmip/lifecycle.py` — compact,
  expire snapshot, orphan files, dan laporan retensi.
- `evidence/deploy/clean_clone_c4_20261217T152825Z.json` — clean clone dengan
  volume baru dan tabel gold terbentuk.
