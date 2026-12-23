# Ringkasan Evidence Governance (BAB IV 4.9)

- Dibuat: 2026-12-22T17:20:01+00:00
- Sumber metadata: `catalog/datasets.yml`
- Jumlah dataset: 16

## Metadata dan ownership

| Pemeriksaan | Hasil |
| --- | --- |
| Dataset tanpa field wajib | 0 |
| Pelanggaran retensi layer (bronze 14 / silver 30 / gold 90) | 0 |
| Owner | `anin`=2, `dhea`=3, `lois`=2, `vio`=9 |
| Klasifikasi | `internal`=15, `restricted`=1 |
| Layer | `bronze`=2, `gold`=6, `serving`=2, `silver`=6 |

Field wajib yang diperiksa: `id`, `name`, `layer`, `domain`, `kind`, `location`, `description`, `owner`, `classification`, `retention_days`.

## Lineage

- Event di spool `evidence/lineage/spool`: 24
- Job yang tercatat: `dbt_build` (2), `dbt_build.mart_context_hourly` (2), `dbt_build.mart_context_price_link` (2), `dbt_build.mart_market` (2), `dbt_build.mart_ml` (2), `dbt_build.mart_sentiment` (2), `dbt_build.mart_sentiment_topic` (2), `publish-serving.context_hourly` (2), `publish-serving.context_price_link` (2), `publish-serving.market_hourly` (2), `publish-serving.sentiment_hourly` (2), `publish-serving.sentiment_topic_hourly` (2)
- Rantai yang diimplementasikan: `bronze -> silver` oleh flow `transform-silver` (`src/bmip/flows/ingestion.py`) dan `market-stream` (`src/bmip/transform/cli.py`); `silver -> gold` oleh `dbt_build`; `gold -> serving` oleh `publish-serving`.
- Edge unik dari spool: 25

| Job | Input | Output |
| --- | --- | --- |
| `dbt_build.mart_context_hourly` | `silver.db/social_context` | `gold.db/mart_context_hourly` |
| `dbt_build.mart_context_hourly` | `silver.db/social_post` | `gold.db/mart_context_hourly` |
| `dbt_build.mart_context_hourly` | `silver.db/social_post_topic` | `gold.db/mart_context_hourly` |
| `dbt_build.mart_context_price_link` | `silver.db/market_ohlcv_1m` | `gold.db/mart_context_price_link` |
| `dbt_build.mart_context_price_link` | `silver.db/market_trades` | `gold.db/mart_context_price_link` |
| `dbt_build.mart_context_price_link` | `silver.db/social_context` | `gold.db/mart_context_price_link` |
| `dbt_build.mart_context_price_link` | `silver.db/social_post` | `gold.db/mart_context_price_link` |
| `dbt_build.mart_context_price_link` | `silver.db/social_post_topic` | `gold.db/mart_context_price_link` |
| `dbt_build.mart_market` | `silver.db/market_ohlcv_1m` | `gold.db/mart_market` |
| `dbt_build.mart_market` | `silver.db/market_trades` | `gold.db/mart_market` |
| `dbt_build.mart_ml` | `silver.db/market_ohlcv_1m` | `gold.db/mart_ml` |
| `dbt_build.mart_ml` | `silver.db/social_context` | `gold.db/mart_ml` |
| `dbt_build.mart_ml` | `silver.db/social_post` | `gold.db/mart_ml` |
| `dbt_build.mart_ml` | `silver.db/social_post_topic` | `gold.db/mart_ml` |
| `dbt_build.mart_ml` | `silver.db/social_sentiment` | `gold.db/mart_ml` |
| `dbt_build.mart_sentiment` | `silver.db/social_post` | `gold.db/mart_sentiment` |
| `dbt_build.mart_sentiment` | `silver.db/social_sentiment` | `gold.db/mart_sentiment` |
| `dbt_build.mart_sentiment_topic` | `silver.db/social_post` | `gold.db/mart_sentiment_topic` |
| `dbt_build.mart_sentiment_topic` | `silver.db/social_post_topic` | `gold.db/mart_sentiment_topic` |
| `dbt_build.mart_sentiment_topic` | `silver.db/social_sentiment` | `gold.db/mart_sentiment_topic` |
| `publish-serving.context_hourly` | `gold.db/mart_context_hourly` | `context_hourly` |
| `publish-serving.context_price_link` | `gold.db/mart_context_price_link` | `context_price_link` |
| `publish-serving.market_hourly` | `gold.db/mart_market` | `market_hourly` |
| `publish-serving.sentiment_hourly` | `gold.db/mart_sentiment` | `sentiment_hourly` |
| `publish-serving.sentiment_topic_hourly` | `gold.db/mart_sentiment_topic` | `sentiment_topic_hourly` |

## Kualitas data dan quarantine

- Laporan terbaru: `evidence/dq/dq_report_20261215T143819Z.json` (generated_at `2026-12-15T14:39:29.884248Z`)
- Status: `pass`; suite: 12; critical: 0; warning: 0

| Suite | Rows | Critical | Warning |
| --- | --- | --- | --- |
| `gold_context_hourly` | 132 | 0 | 0 |
| `gold_context_price_link` | 95 | 0 | 0 |
| `gold_market` | 3840 | 0 | 0 |
| `gold_ml` | 3840 | 0 | 0 |
| `gold_sentiment` | 754 | 0 | 0 |
| `gold_sentiment_topic` | 98 | 0 | 0 |
| `silver_market` | 230400 | 0 | 0 |
| `silver_market_trades` | 282000 | 0 | 0 |
| `silver_social_context` | 113 | 0 | 0 |
| `silver_social_post` | 115 | 0 | 0 |
| `silver_social_post_topic` | 144 | 0 | 0 |
| `silver_social_sentiment` | 115 | 0 | 0 |

- Bukti fault DQ: `evidence\faults\C3D_dq_20261218T114926Z.json` status `PASS`; gate_blocked=`True`; quarantine_action=`quarantine`.
- Bucket/namespace `quarantine` disiapkan di `deploy/lakekeeper/bootstrap.py`; jalur karantina stream dan batch ada di `src/bmip/transform/stream.py` dan `src/bmip/transform/silver.py`.
