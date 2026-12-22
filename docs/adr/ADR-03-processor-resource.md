# ADR-03: Batch/stream processor dan batas resource

- Status: accepted
- Date: 2026-12-22
- Scope: processor batch, stream processor, dan orkestrasi

## Konteks

Volume data BMIP relatif kecil (lima simbol, data per menit/jam) dan seluruh
platform harus berjalan di empat laptop Windows dengan RAM 16–32 GB. Solusi
processor harus cukup ringan untuk dijalankan lokal, tetapi tetap menyediakan
retry, backfill, quality gate, dan event-time processing.

## Keputusan

1. **Batch processor:** Python + dbt-duckdb untuk transformasi, PyIceberg untuk
   commit ke lakehouse, dan Prefect 3 sebagai orkestrator.
2. **Stream processor:** Python dengan `confluent-kafka` dan micro-batch ke
   PyIceberg. Processor membaca hingga 1.000 record per poll (timeout 500 ms),
   membentuk bar OHLCV satu menit berbasis event time, lalu menulis ke silver.
3. **Penempatan:** layanan container dijalankan memakai Docker Compose profil
   `n1`–`n4`. Pada implementasi saat ini `market-producer` dan
   `stream-processor` dijalankan sebagai proses host di N1 melalui `make stream`
   / `python -m bmip.transform.cli stream --follow`, bukan sebagai container
   Compose. Hal ini memudahkan akses ke broker dan volume kerja pada lingkungan
   Windows, tetapi konsumsi resource-nya tidak dibatasi `mem_limit` Compose.
4. **Orkestrasi:** Prefect deployment `harvest-social`, `transform-silver`, dan
   `transform-gold` dijadwalkan per jam; `backfill-gold` dijalankan manual
   dengan parameter rentang. Work pool `local-process` dibatasi concurrency 1
   agar penulisan DuckDB/PyIceberg tidak bertabrakan.
5. **Batas resource:** service container memiliki `mem_limit` dan `cpus` pada
   overlay node. N1 memuat layanan edge, broker, storage, dan query; N2 memuat
   Prefect/MLflow/ML; N3 governance/UI; N4 observability. Angka aktual dan
   keterbatasan N1 sebagai SPOF dicatat di `docs/runbooks/node-profiles.md`.

## Alternatif dan trade-off

| Alternatif | Alasan tidak dipilih |
| --- | --- |
| Spark Structured Streaming / batch | Butuh 3–4 GB dan JVM; tidak sepadan untuk volume data ini |
| Flink | Kompleks untuk operasi lokal empat laptop dan tidak diperlukan untuk window 1 menit |
| Airflow | Lebih berat dari Prefect; Prefect sudah Python-native dan cukup untuk retry/backfill |
| Stream processor sebagai container wajib | Menambah kompleksitas akses Docker socket/broker di Windows tanpa nilai tambah untuk demo |

Konsekuensi: throughput stream dibatasi oleh satu proses Python dan satu
broker; benchmark 100 trade/s dijalankan tanpa sink sehingga belum mewakili
batas end-to-end penuh. Target 1.000 trade/s pada arsitektur awal harus
diperlakukan sebagai target desain, bukan hasil terverifikasi. Batch
transformasi melakukan rebuild tabel DuckDB lalu overwrite partisi, bukan
incremental materialization murni; idempotensi dijamin di lapisan publish.

## Bukti implementasi

- `prefect.yaml` — deployment, jadwal, dan work pool.
- `src/bmip/flows/ingestion.py` — retry task, urutan quality gate, publish.
- `src/bmip/transform/stream.py` — `stream_poll_max_records`,
  `stream_watermark_delay_seconds`, `stream_correction_window_minutes`.
- `deploy/compose.node1.yml`–`compose.node4.yml` — `mem_limit`, `cpus`, port.
- `evidence/benchmark/matrix.json` — throughput replay dan batas pengukuran.
