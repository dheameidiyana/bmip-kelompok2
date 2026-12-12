# Handoff A → B

| Field | Nilai |
|---|---|
| Dari | A |
| Untuk | B |
| Tanggal | 2026-12-12 |
| Status | Selesai, dengan deviasi freshness historis |
| Branch tujuan | `dev` |

## 1. Ringkasan pekerjaan A

| Task | PR | Hasil |
|---|---|---|
| A1 | #9 | Baseline `dev`, `dev-up` + MLflow, CI coverage, evidence policy |
| A2 | #10 | Backfill Binance klines ke silver |
| A3 | #11 | Backfill Bluesky + `until` + `skipped_no_posts` |
| A4 | #12 | Gold/serving refresh + migrasi schema |

## 2. Data yang siap untuk B

| Tabel | Baris | Kunci | Rentang |
|---|---|---|---|
| `bronze.social_post_raw` | 871 | `post_uri` | 2026-11-10 s/d 2026-12-11 |
| `silver.social_post` | 840 | `post_key` | 2026-11-10 s/d 2026-12-11 |
| `silver.social_sentiment` | 840 | `post_key` | 2026-11-10 s/d 2026-12-11 |
| `silver.market_ohlcv_1m` | 230.400 | `(symbol, window_start)` | 2026-11-10 s/d 2026-12-11 |
| `gold.mart_sentiment` | 754 | `window_start` | 2026-11-10 s/d 2026-12-11 |
| `gold.mart_market` | 3.840 | `(symbol, window_start)` | 2026-11-10 s/d 2026-12-11 |
| `gold.mart_ml` | 3.840 | `(symbol, window_start)` | 2026-11-10 s/d 2026-12-11 |

Serving:

| Tabel | Baris |
|---|---|
| `serving.market_hourly` | 3.840 |
| `serving.sentiment_hourly` | 754 |
| `serving.market_latest` | 5 |
| `serving.predictions` | 3 |
| `serving.catalog_datasets` | 11 |

Binance: 5 simbol × 32 hari × 1.440 bar = 230.400 bar, 0 failure, 0 duplikat.
Bluesky: 843 post terlihat, 838 diterima, 5 ditolak kontrak, 0 failure;
silver 840 post (termasuk data lama), 0 duplikat `post_key`.

## 3. Yang berubah di kode

- `iter_bluesky_search` menerima `until`.
- `run_social_batch` mengembalikan `skipped_no_posts`, bukan exception.
- Live harvester membatasi `since` ke maksimal 24 jam.
- Script baru:
  - `scripts/backfill_binance.py`
  - `scripts/backfill_bluesky.py`
- Makefile:
  - `make backfill-binance`
  - `make backfill-bluesky`
  - `make backfill`

## 4. Cara verifikasi ulang

```powershell
# Binance
python scripts/backfill_binance.py --start 2026-11-10 --end 2026-12-11

# Bluesky
python scripts/backfill_bluesky.py --start 2026-11-13 --end 2026-12-11 --window-hours 12

# Silver sosial + gold + serving
python scripts/build_gold.py
python scripts/c3c_migrate.py
python scripts/serve_load.py
python scripts/serve_load.py --counts
```

Query cek:

```sql
select post_key, count(*) from silver.social_post group by 1 having count(*) > 1;
select event_date, count(*) from silver.social_post group by 1 order by 1;
select symbol, min(window_start), max(window_start), count(*)
from silver.market_ohlcv_1m group by 1 order by 1;
select min(window_start), max(window_start), count(*) from gold.mart_sentiment;
```

## 5. Deviasi dan known issues

1. **Freshness `stale`**: data berakhir 11 Des 23:00; jam sekarang 12 Des.
   Ini wajar untuk backfill. Untuk demo replay, set
   `BMIP_AS_OF=2026-12-12T00:30:00Z` saat menjalankan loader dan API.
2. **Predictions** masih dari 30 Nov. Retrain mingguan adalah task C1.
3. **Bluesky 30 hari**: post lebih tua ditolak `SOCIAL_MAX_AGE`.
4. **Live Bluesky** bisa `skipped_no_posts`; bukan kegagalan.
5. **Bronze sosial** punya 31 duplikat URI lintas jendela/topik; silver
   didedup berdasarkan `post_key`.
6. **Backfill Binance** memakai klines, bukan aggTrades. Bronze trade historis
   tidak diisi.
7. **Serving schema lama**: jalankan `make c3c-migrate` sebelum `make serving`
   jika `catalog_datasets.status` belum ada.

## 6. Titik mulai untuk B1

- Baca `silver.social_post` (`text`, `hashtags`, `event_ts`, `post_key`).
- Baca `silver.social_sentiment` (`sentiment_score`, `sentiment_label`).
- Mapping topik belum ada. B1 perlu:
  - `src/bmip/transform/topics.py`
  - tabel `silver.social_post_topic`
  - agregat `gold.mart_sentiment_topic`
  - endpoint `/v1/sentiment/topics`
  - panel dashboard
- Jangan mengubah `bronze.social_post_raw`; itu append-only.
- Jangan menurunkan `SOCIAL_MAX_AGE` tanpa persetujuan; itu guard live.

## 7. Checklist penerimaan B

- [ ] Bisa membaca `silver.social_post` dan `silver.social_sentiment`.
- [ ] Menjalankan ulang query cek tanpa error.
- [ ] Memahami deviasi freshness dan predictions.
- [ ] Siap mulai B1 (mapping topik).

## 8. Rollback

- Revert PR A2/A3/A4.
- Data silver/gold/serving dapat dibangun ulang dari bronze dan Binance Vision.
- Migrasi schema bersifat additive.
