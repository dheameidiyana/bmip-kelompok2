# BMIP - Bitcoin Market Intelligence Platform

Platform data end-to-end untuk menguji apakah sentimen publik Bluesky menambah
nilai prediksi volatilitas jangka pendek pada lima pasangan spot Binance
(`BTCUSDT`, `ETHUSDT`, `BNBUSDT`, `SOLUSDT`, `XRPUSDT`) di luar data market.

Pipeline mencakup ingestion, streaming, lakehouse, fitur Feast, training
MLflow, serving API, dashboard, katalog, lineage, dan observability.

Status: rilis `v1.1-topic-context` (2026-12-18). Rencana pekerjaan pekan ini
ada di [`docs/workplan-minggu-ini.md`](docs/workplan-minggu-ini.md).

## Rilis v1.1-topic-context

Status: rilis final — `main` sudah di-merge fast-forward dari `dev` dan tag
`v1.1-topic-context` dibuat pada 2026-12-18 (sebelumnya kandidat di `dev`
`1866b4e`).

Rilis ini mencakup sentimen per topik (B1), konteks penyebab pergerakan harga
(B2), fitur topik/konteks di `gold.mart_ml` dan Feast (B3;
`sentiment_topic_1h`, `context_1h`), ML/serving/API/dashboard (C1–C4), serta
hardening empat node, benchmark/fault injection, clean clone, dan demo N1
(D1–D4). Closeout D1 menambahkan 5 dataset baru ke katalog (total 16), 5 suite
DQ, freshness SLO `sentiment_topic`/`context`, dan verifikasi lineage. Champion
N1 saat ini v3 (`e2_ridge`, gate MAE +7,98%). Catatan rilis, evidence, dan
deviasi yang diketahui ada di
[`docs/releases/v1.1-topic-context.md`](docs/releases/v1.1-topic-context.md).

## Komponen

| Lapisan | Teknologi |
| --- | --- |
| Ingestion | Python, Binance aggTrades, Bluesky |
| Streaming | Redpanda |
| Storage | PostgreSQL, MinIO, Lakekeeper (Iceberg) |
| Transformasi | dbt, DuckDB |
| Kualitas | Great Expectations |
| Fitur | Feast |
| ML | MLflow, Prefect |
| Serving | FastAPI, Streamlit |
| Governance | Marquez, catalog portal |
| Observability | Prometheus, Grafana, Loki, Alertmanager |

## Prasyarat

- Docker Desktop dengan Docker Compose v2
- Python 3.11
- GNU Make dan Git Bash (Windows: `winget install ezwinports.make`)
- Tailscale (hanya untuk deployment empat node)

## Menjalankan cepat (satu laptop)

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -e ".[dev,ml,dashboard]"

.\scripts\make.ps1 secrets
.\scripts\make.ps1 dev-up
.\scripts\make.ps1 doctor
```

`secrets` membuat `.env` berisi password acak. File itu tidak boleh di-commit.
`dev-up` menyalakan stack, bootstrap MinIO/Lakekeeper, dan menjalankan health
check. Overlay `deploy/compose.ml.yml` ikut dimuat, jadi MLflow dan database ML
dinyalakan juga. Start pertama bisa memakan beberapa menit karena API menunggu
MLflow healthy.

Jika ingin menjalankan tanpa MLflow (predictor nonaktif), set
`MLFLOW_TRACKING_URI=` kosong di `.env` sebelum `dev-up`.

Di Linux/macOS gunakan `make` sebagai pengganti `.\scripts\make.ps1`.

## Deployment empat node

Urutan start wajib N1 -> N2 -> N3 -> N4.

| Node | Peran | Layanan utama |
| --- | --- | --- |
| N1 | edge, storage, query | Traefik, API, PostgreSQL core, MinIO, Lakekeeper, Redpanda |
| N2 | processing, ML | API replica, PostgreSQL ML, MLflow, Prefect |
| N3 | governance, UI, docs | dashboard, catalog, PostgreSQL gov, Marquez, docs |
| N4 | observability | Prometheus, Grafana, Loki, Alertmanager |

Di setiap laptop:

```powershell
.\scripts\make.ps1 node1-up   # N1
.\scripts\make.ps1 node2-up   # N2
.\scripts\make.ps1 node3-up   # N3
.\scripts\make.ps1 node4-up   # N4
```

- Salin `.env` canonical dari N1 ke N2/N3/N4 lewat jalur aman.
- Jangan jalankan `make secrets` di N2/N3/N4; itu membuat password berbeda.
- Alamat tailnet dan port per node ada di `deploy/env/node*.env`.

## Port default

| Layanan | Port |
| --- | --- |
| Traefik HTTP/HTTPS | 80 / 443 |
| API | 8000 |
| PostgreSQL core | 5432 |
| MinIO / console | 9000 / 9001 |
| Lakekeeper | 8181 |
| Redpanda | 19092 / 9644 |
| MLflow | 5000 |
| Prefect | 4200 |
| Dashboard | 8501 |
| Catalog | 8502 |
| Marquez API / web | 5002 / 3002 |
| Prometheus | 9090 |
| Grafana | 3000 |
| Loki | 3100 |
| Alertmanager | 9093 |

## Perintah umum

| Perintah | Fungsi |
| --- | --- |
| `make doctor` | Cek kesehatan seluruh service |
| `make lint` | Ruff dan sqlfluff |
| `make test` | Unit dan contract test |
| `make ci` | Validasi compose, lint, dan test |
| `make ingest-once` | Replay satu batch market dan sosial |
| `make backfill-binance` | Backfill klines Binance ke silver |
| `make backfill-bluesky` | Backfill post Bluesky ke bronze |
| `make backfill` | Jalankan kedua backfill |
| `make stream` | Jalankan stream processor |
| `make transform` | Jalankan dbt silver dan gold |
| `make gold` | Bangun gold marts dan publish ke Iceberg |
| `make serving` | Muat gold ke PostgreSQL serving |
| `make c3c-migrate` | Terapkan migrasi katalog/serving |
| `make prefect-deploy` | Daftarkan deployment Prefect |
| `make backup` / `make restore` | Backup dan restore PostgreSQL |
| `make docs` | Build dan host dokumentasi dbt/GX |

## Dokumentasi

- `ARCHITECTURE.md` - arsitektur dan keputusan desain
- `docs/spec-mapping.md` - pemetaan kebutuhan ke implementasi dan status
- `docs/workplan-minggu-ini.md` - rencana kerja sekuensial A/B/C/D
- `docs/runbooks/` - prosedur operasi dan respons alert
- `docs/data-dictionary.md` - definisi tabel dan kolom
- `evidence/README.md` - kebijakan bukti; daftar bukti ada di `evidence/index.md`

## Keamanan

- Jangan commit `.env`, private key, sertifikat, atau credential.
- `deploy/traefik/certs/` dan `deploy/traefik/users.htpasswd` diabaikan Git.
- Tailscale ACL ada di `deploy/tailscale/acl.json`.
- Alamat tailnet di `deploy/env/node*.env` bukan secret, tetapi jangan
  dipublikasikan ulang di luar repo ini.
- Bukti di `evidence/` tidak boleh memuat secret atau PII.
