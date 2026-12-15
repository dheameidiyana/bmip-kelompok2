# Feast materialization

Feature views yang dikelola repo ini:

- `market_features_1m` — fitur pasar 1 menit;
- `sentiment_1h` — sentimen agregat per jam;
- `sentiment_topic_1h` — sentimen per topik/simbol dari `gold.mart_ml`;
- `context_1h` — share kategori penyebab dan arah bullish/bearish;
- `market_hourly` — OHLCV + volatilitas per jam.

## 1. Prasyarat: snapshot beku

`scripts/c3b_feast_build.py` membaca metadata `evidence/ml/dataset_*.json`
terbaru dan Parquet snapshot yang ditunjuk metadata tersebut (biasanya
`data/ml/snapshots/mart_ml_<snapshot_id>.parquet`, di-ignore Git). Jika belum
ada snapshot (misalnya clean clone), bangkitkan dari `gold.mart_ml`:

```powershell
@'
from datetime import UTC, datetime
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(".env")
from bmip.common.config import get_settings
from bmip.ml.dataset import load_mart_ml, save_snapshot, write_metadata
settings = get_settings()
frame, snapshot_id = load_mart_ml(settings)
snapshot = save_snapshot(settings, frame, snapshot_id)
stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
write_metadata(snapshot, Path("evidence/ml") / f"dataset_{stamp}.json")
print(snapshot.path, len(frame))
'@ | .\.venv\Scripts\python.exe -
```

`DATASET_REGISTRY_SOURCE`/`FEATURE_SOURCE` tidak memengaruhi snapshot;
snapshot selalu diambil dari `gold.mart_ml` (yang sudah memuat fitur topik dan
konteks hasil B1–B3).

## 2. Nyalakan postgres-ml dan database Feast

`postgres-ml` berada di profile `n2`; port host `5434` dipublikasikan oleh
`deploy/compose.dev.yml`, dan compose membutuhkan profile `n1` karena service
ML mereferensikan `minio`. Perintah yang sudah terbukti:

```powershell
docker compose --env-file .env --profile n1 --profile n2 `
  -f deploy/compose.base.yml -f deploy/compose.dev.yml -f deploy/compose.ml.yml `
  up -d postgres-ml feast-db-init
```

Tunggu sampai `postgres-ml` healthy dan `feast-db-init` selesai (`Exited (0)`).
Jika `feast apply` macet di `localhost`, pastikan `.env` memakai
`FEAST_POSTGRES_HOST=127.0.0.1` untuk host; container API memakai
`postgres-ml`.

## 3. Build offline source, apply, dan materialize

```powershell
python scripts/c3b_feast_build.py
python scripts/c3b_feast.py --skip-db-create
```

`c3b_feast_build.py` menulis `data/feast/offline.parquet` (3.830 baris saat
data 10 Nov–11 Dec 2026) dan `data/feast/market_hourly.parquet`.
`c3b_feast.py` menerapkan kelima feature view lalu mematerialisasi semua view
ke online store Postgres; output JSON memuat `online_probe` termasuk
`topic_sent_mean_1h` dan `ctx_regulation_1h`. Gunakan `--start/--end` hanya
jika ingin materialisasi rentang tertentu.

## 4. Verifikasi parity dan online read

```powershell
python scripts/c3b_parity.py
$env:FEATURE_SOURCE = "feast"
python scripts/c3b_feature_age.py --as-of 2026-12-12T00:30:00Z
```

`c3b_parity.py` membandingkan semua fitur historis Feast (termasuk 13 fitur
topik/konteks) dengan snapshot beku dan menulis
`evidence/ml/pit-parity_<stamp>.json` (`pass=true`, `max_abs_diff=0` pada data
acuan). `c3b_feature_age.py` menulis `evidence/ml/feature-age_<stamp>.json`;
dengan `FEATURE_SOURCE=feast` umur fitur online 5.400 detik (SLO 7.200 detik)
dan semua simbol berstatus `ok` pada `as_of` 2026-12-12T00:30:00Z.

## 5. Catatan API host

API container di network Compose memakai `LAKE_READER=duckdb` dan hostname
internal `minio`. Jika menjalankan API langsung di host untuk evidence,
gunakan `LAKE_READER=pyiceberg` dan `BMIP_AS_OF=2026-12-12T00:30:00Z` agar
pembacaan katalog Iceberg tidak mencoba me-resolve `minio:9000` dari host.

## 6. Evidence

- `evidence/ml/dataset_<stamp>.json` — metadata snapshot beku;
- `evidence/ml/feast-apply_<stamp>.json` — hasil apply + materialize + probe;
- `evidence/ml/pit-parity_<stamp>.json` — hasil parity;
- `evidence/ml/feature-age_<stamp>.json` — umur fitur online.
