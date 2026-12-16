# Handoff B → C

| Field | Nilai |
|---|---|
| Dari | B |
| Untuk | C |
| Tanggal | 2026-12-15 |
| Status | Accepted with deviations (C, 2026-12-16); B1–B3 sudah di-merge ke `dev` via PR #14–#16 |
| Branch tujuan | `dev` |

## 1. Ringkasan pekerjaan B

| Task | Branch | Commit | Hasil |
|---|---|---|---|
| B1 | `feat/b1-topic-sentiment` | `d308fcc`, `74f80bd` | Matcher topik, `silver.social_post_topic`, `gold.mart_sentiment_topic`, `/v1/sentiment/topics`, panel dashboard, evidence API |
| B2 | `feat/b2-price-context` | `6a317fa`, `689f265` | `context.py` rules-v1, `silver.social_context`, `gold.mart_context_hourly`, `gold.mart_context_price_link`, `/v1/context/latest`, `/v1/context/causes`, panel dashboard, evidence API |
| B3 | `feat/b3-features` | `3ea7714` + commit evidence | 13 fitur topik/konteks di `gold.mart_ml`, feature view Feast `sentiment_topic_1h` + `context_1h`, parity dan feature age evidence |

## 2. Yang siap untuk C

- **B1**: `gold.mart_sentiment_topic` (98 baris); endpoint
  `GET /v1/sentiment/topics?symbol=BTCUSDT|MARKET`; panel "Sentimen per Topik".
- **B2**: `silver.social_context` (klasifikasi rule-based, 91,15% non-`other`
  pada data saat ini); `gold.mart_context_hourly` (132 baris);
  `gold.mart_context_price_link` (95 baris); endpoint
  `GET /v1/context/latest?symbol=...` dan `GET /v1/context/causes?symbol=...`;
  panel "Konteks Penyebab Pergerakan".
- **B3**: `gold.mart_ml` sekarang memiliki 13 kolom tambahan (tanpa null):
  `topic_sent_mean_1h`, `topic_sent_pos_share`, `topic_sent_neg_share`,
  `topic_post_count_1h`, `topic_engagement_1h`, `ctx_regulation_1h`,
  `ctx_etf_1h`, `ctx_macro_1h`, `ctx_security_1h`, `ctx_technical_1h`,
  `ctx_adoption_1h`, `ctx_bull_share_1h`, `ctx_bear_share_1h`. Fitur dihitung
  dari jam t-1 untuk baris `window_start = t` (point-in-time, tanpa leakage).
- **Feast**: 5 feature view terdaftar dan materialized di Postgres online store
  (`bmip-postgres-ml-1`, port 5434): `market_features_1m`, `sentiment_1h`,
  `sentiment_topic_1h`, `context_1h`, `market_hourly`.
- **OpenAPI**: `contracts/openapi.json` sudah memuat route B1 dan B2.

## 3. Evidence

| Path | Isi |
|---|---|
| `evidence/api/sentiment-topic_20261215T113413Z.json` | B1 `/v1/sentiment/topics` BTCUSDT 3 baris, MARKET 1 baris, source `lake`, `stale=false` |
| `evidence/api/context_20261215T120612Z.json` | B2 `/v1/context/latest` BTCUSDT + MARKET, `/v1/context/causes` 48 baris, ringkasan classifier dan dashboard |
| `evidence/ml/dataset_20261215T122533Z.json` | Metadata snapshot beku `mart_ml@5140919656823466503` (3.830 baris, 5 simbol) |
| `evidence/ml/feast-apply_20261215T122725Z.json` | 5 feature view materialized, online probe termasuk `sentiment_topic_1h` dan `context_1h` |
| `evidence/ml/pit-parity_20261215T122923Z.json` | Parity Feast historis 3.830 baris × 28 fitur, `pass=true`, semua `max_abs_diff=0` |
| `evidence/ml/feature-age_20261215T123014Z.json` | Feature age online 5.400 s (SLO 7.200 s), semua 5 simbol `ok` |

Parquet snapshot ada di `data/ml/snapshots/mart_ml_5140919656823466503.parquet`
(di-ignore Git, bisa dibangun ulang dari `gold.mart_ml`).

## 4. Cara verifikasi ulang

```powershell
# Lint dan test
python -m ruff check src scripts tests deploy feature_repo
python -m pytest -q

# Build gold + publish Iceberg (sekitar 2-3 menit)
$env:BMIP_AS_OF = "2026-12-12T00:30:00Z"
python scripts/build_gold.py

# API di host: gunakan fallback PyIceberg (lihat Deviasi)
$env:LAKE_READER = "pyiceberg"
$env:BMIP_AS_OF = "2026-12-12T00:30:00Z"
python -m uvicorn bmip.api.main:create_app --factory --host 127.0.0.1 --port 8000

# Feast (postgres-ml harus hidup)
docker compose --env-file .env --profile n1 --profile n2 `
  -f deploy/compose.base.yml -f deploy/compose.dev.yml -f deploy/compose.ml.yml `
  up -d postgres-ml feast-db-init
python scripts/c3b_feast_build.py
python scripts/c3b_feast.py --skip-db-create
python scripts/c3b_parity.py

$env:FEATURE_SOURCE = "feast"
python scripts/c3b_feature_age.py --as-of 2026-12-12T00:30:00Z
```

Hasil terakhir: `pytest -q` lulus (259 test), ruff dan sqlfluff bersih,
parity `pass=true` dengan hash expected/actual sama, feature age 5.400 s.

## 5. Deviasi dan known issues

1. **API di host butuh `LAKE_READER=pyiceberg`.** Katalog Iceberg mengembalikan
   lokasi data `http://minio:9000/...` yang tidak bisa di-resolve dari host,
   sehingga reader DuckDB gagal (`IOException: Could not resolve hostname`).
   Fallback PyIceberg berhasil dan dipakai untuk evidence API. Di dalam network
   Compose (service `api`) hostname `minio` ter-resolve; tidak perlu mengubah
   default `.env` (`LAKE_READER=duckdb`).
2. **`dominant_cause_up/down` nullable.** Kolom ini adalah kategori tertinggi
   di antara post `bullish`/`bearish` pada jam tersebut; jika tidak ada post
   dengan arah tersebut, nilainya `NULL` dan dashboard mengabaikannya.
3. **Konteks terbaru BTCUSDT** pada data saat ini adalah jam
   `2026-12-11T20:00:00Z` dengan satu bucket netral; `/v1/context/causes`
   memberikan gambaran cause saat harga naik/turun sepanjang rentang.
4. **Snapshot Feast** tidak ada di clean clone karena `data/` di-ignore.
   `c3b_feast_build.py` membaca snapshot dari metadata
   `evidence/ml/dataset_*.json`; bila snapshot hilang, bangun ulang dari
   `gold.mart_ml` (lihat `src/bmip/ml/dataset.py`).
5. **Branch B2 dan B3 bertumpuk (stacked)** karena PR B1 belum di-merge C.
   Urutan merge: B1 → B2 → B3.
6. **`feast_training_frame`/`latest_features` modelling** masih memakai fitur
   lama (`MARKET_FEATURES`, `SENTIMENT_FEATURES`); konstanta
   `TEXT_FEATURES`/`SENTIMENT_TOPIC_FEATURES`/`CONTEXT_FEATURES` sudah tersedia
   di `src/bmip/ml/dataset.py` untuk C1.
7. **Container `bmip-postgres-ml-1`** dinyalakan untuk materialisasi Feast;
   volume `bmip_postgres-ml-data` tetap ada. Stop dengan Compose jika tidak
   dipakai (`docker compose ... stop postgres-ml`).

## 6. Untuk C

1. **C1**: perluas kontrak fitur training/prediksi agar memakai 13 fitur teks
   baru dari `TEXT_FEATURES`, lalu jalankan retrain dan simpan evidence.
2. **C2**: tambahkan tabel serving `sentiment_topic_hourly`, `context_hourly`,
   `context_price_link`; endpoint lake-direct B1/B2 sudah tersedia dan bisa
   dijadikan acuan bentuk respons/freshness.
3. **C3**: panel "Sentimen per Topik" dan "Konteks Penyebab Pergerakan" sudah
   ada di dashboard; lengkapi screenshot/stale state evidence.
4. PR #14 (B1), #15 (B2), dan #16 (B3) sudah di-merge squash berurutan ke
   `dev` atas persetujuan user; reviewer C dan komentar `handoff accepted`
   belum terpenuhi dan dicatat sebagai deviasi di body PR. C dapat mulai dari
   `dev` terbaru.

## 7. Rollback

- B3: `git revert 3ea7714` (plus commit evidence B3); hapus view Feast baru
  dari `feature_repo/features.py` lalu `feast apply`/materialize ulang bila perlu.
- B2: `git revert 689f265 6a317fa`.
- B1: `git revert 74f80bd d308fcc`.
- Semua perubahan tabel Iceberg bersifat aditif; data lama tetap dapat dibaca
  setelah revert kode.

## 8. Acceptance C

Status: **accepted with deviations**. Base: `dev@1112bde`.

- Review C dilakukan retroaktif saat preflight C1; tidak ada rework B.
- Code, contract, unit test, dan environment lokal sudah diverifikasi.
- Deviasi data lokal: `gold.mart_ml` saat ini hanya 42 baris/1 simbol dan tabel
  B1/B2 belum ada di Lakekeeper lokal, sehingga snapshot B
  `mart_ml@5140919656823466503` (3.830 baris) tidak dapat direproduksi dari
  environment ini. C1 training evidence diblokir sampai data B dipulihkan.
- `clean clone partial` dan `demo N1 offline` tetap dicatat; keduanya bukan
  blocker untuk review code C1.
- `main` tidak diubah dan tetap `99a3117`.
