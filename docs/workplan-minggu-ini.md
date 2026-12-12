# Rencana Kerja BMIP — Pekan 12–20 Desember 2026

> Dokumen ini adalah rencana eksekusi, bukan laporan akhir.
> Laporan akhir **dikecualikan** dari lingkup pekerjaan ini.
> Semua pekerjaan dijalankan **sekuensial** A → B → C → D. Tidak ada dua
> pekerjaan yang diintegrasikan bersamaan.

---

## 0. Ringkasan

| Field | Nilai |
|---|---|
| Tujuan | Menutup seluruh pekerjaan yang belum selesai, merapikan GitHub, dan menambahkan empat spesifikasi baru |
| Mulai | Sabtu, 12 Desember 2026 |
| Target jalur wajib | Sabtu, 19 Desember 2026 (Hari 8) |
| Buffer | Minggu, 20 Desember 2026 (Hari 9) |
| Model kerja | Satu alur sekuensial; satu pemilik aktif per blok hari |
| Repo | `dheameidiyana/bmip-kelompok2` |
| Branch integrasi | `dev` |
| Branch default | `main` (saat ini masih skeleton) |

### Empat spesifikasi tambahan yang wajib selesai

1. **Backfill** data Binance (market) dan Bluesky (sosial).
2. **Retrain terjadwal** seminggu sekali.
3. **Sentimen per topik** (BTC, ETH, BNB, SOL, XRP), bukan hanya agregat pasar.
4. **Konteks penyebab naik/turun harga** dari teks, bukan hanya skor sentimen.

---

## 1. Kondisi awal yang sudah diverifikasi

| Temuan | Bukti | Dampak |
|---|---|---|
| `main` masih skeleton | `534d886`, 26 file, 139 commit di belakang `dev` | Repo publik terlihat belum jadi |
| Tag `v1.0-demo` basi | 23 commit di belakang `dev` | Rilis tidak memuat four-node + cleanup |
| `dev` sinkron | `90f42e4`, CI success | Baseline aman untuk mulai |
| Evidence dihapus | 372 file dihapus di `3e36b39`; hanya `evidence/.gitkeep` yang di-track | Klaim PASS tidak bisa diverifikasi |
| Skrip bukti dihapus | 43 skrip (`c3d_*`, `w2d_*`, `w2a_*`, `w2b_*`, `w2c_*`) | Sebagian hasil tidak bisa diregenerasi |
| Dokumen desain dihapus | `ARCHITECTURE.md`, `workplan.md`, `docs/spec-mapping.md`, ADR, handoff | Tidak ada source of truth arsitektur |
| `dev-up` rusak | `COMPOSE_DEV` tidak memuat `compose.ml.yml`; API image memuat predictor MLflow | Quickstart gagal, API `unhealthy` |
| Review PR nol | PR #5–#8 `reviews: []` | DoD review approval tidak terpenuhi |
| Coverage tidak digerbang | CI hanya `pytest`; `--cov-fail-under=40` hanya di `make test-cov` | Klaim 40% tidak otomatis |
| Empat node partial | N1 SPOF, firewall/hosts pending, RAM/disk N3/N4 belum diukur, ACL user-plane belum didemokan | Deployment belum tuntas |
| ML partial | Live promotion deferred, registry kosong di clean clone | Klaim ML belum penuh |
| DQ live partial | `gold-market-lag` critical pada snapshot live | Gate gold belum hijau penuh |
| Sosial live gagal | Bluesky `200` tetapi 0 post valid | Ingestion live belum andal |
| Data dashboard stale | Fixture historis ~24 Nov; 25 trade live belum masuk gold/serving | Demo belum segar |
| Retrain mingguan | Sudah ada `cron "0 2 * * 0"` di `prefect.yaml` | Perlu verifikasi + bukti + alert |

---

## 2. Aturan eksekusi sekuensial

1. **Satu pekerjaan aktif.** Pekerjaan berikutnya baru boleh mulai setelah PR
   pekerjaan sebelumnya **merged ke `dev`** dan gate handoff lolos.
2. **Satu branch per pekerjaan.** Format: `<tipe>/<task-id>-<owner>`.
   Contoh: `feat/b1-topic-sentiment-a`.
3. **PR wajib.** Base `dev`, minimal 1 reviewer (pemilik task berikutnya),
   CI hijau, tidak ada secret, evidence terlampir di deskripsi PR.
4. **Merge squash.** Hapus branch setelah merge. Tidak ada commit langsung ke
   `dev` kecuali perbaikan darurat yang disepakati.
5. **Handoff gate** di akhir setiap task:
   - `make ci` hijau.
   - Evidence dibuat dan bisa dibuka.
   - Dokumen/runbook diperbarui.
   - Deskripsi PR memuat: ringkasan, cara verifikasi, risiko, rollback.
   - Pemilik berikutnya menulis "handoff accepted" di komentar PR.
6. **Pekerjaan panjang boleh berjalan di background** (backfill, training),
   tetapi implementasi, verifikasi, dan integrasinya tetap sekuensial.
7. **Tidak ada `down -v`, reset volume, atau prune** tanpa persetujuan eksplisit.

### Rotasi review

| PR | Penulis | Reviewer wajib |
|---|---|---|
| A1–A4 | A | B |
| B1–B3 | B | C |
| C1–C4 | C | D |
| D1–D4 | D | A |
| Rilis akhir | D | A + B |

---

## 3. Peta pekerjaan dan pembagian

| Blok | Hari | Pemilik | Fokus | Task |
|---|---|---|---|---|
| Fondasi & data | 1–2 | **A** | GitHub, quickstart, backfill, refresh | A1–A4 |
| Enrichment teks | 3–4 | **B** | Sentimen per topik, konteks penyebab, Feast | B1–B3 |
| ML & serving | 5–6 | **C** | Fitur baru, retrain, API, dashboard, promosi | C1–C4 |
| Hardening & rilis | 7–8 | **D** | DQ, observability, four-node, benchmark, rilis | D1–D4 |

Isi nama anggota:

| Label | Nama | Peran utama |
|---|---|---|
| A | ________________ | Repo, ingestion, backfill |
| B | ________________ | Transformasi, NLP, dbt, Feast |
| C | ________________ | ML, serving, API, dashboard |
| D | ________________ | QA, observability, deployment, rilis |

---

## 4. Detail pekerjaan

### A — Fondasi, GitHub, dan backfill (Hari 1–2)

#### A1. Finalisasi GitHub dan baseline `dev`
**Estimasi:** 6 jam  
**Dependensi:** tidak ada  
**Branch:** `chore/a1-final-dev`

Langkah:
1. Sinkronkan `dev`, buat branch `chore/a1-final-dev`.
2. Perbaiki `dev-up`:
   - Tambahkan `-f deploy/compose.ml.yml` ke `COMPOSE_DEV`, **atau**
   - set `MLFLOW_TRACKING_URI=` kosong khusus profil dev dan dokumentasikan
     bahwa predictor nonaktif.
   - Rekomendasi: tambahkan overlay ML agar perilaku sama dengan image.
3. Uji dari kondisi bersih: `make dev-up`, `make doctor`, dashboard `200`.
4. Pulihkan dokumen desain dari history:
   - `git show 3e36b39^:ARCHITECTURE.md > ARCHITECTURE.md`
   - tulis ulang `docs/spec-mapping.md` sesuai kondisi saat ini (F-01..F-20,
     status PASS/PARTIAL dan bukti yang benar-benar ada).
5. Kebijakan evidence:
   - buat `evidence/README.md` dan `evidence/index.md`;
   - ubah `.gitignore` agar evidence kurasi bisa di-track
     (`/evidence/runtime/` tetap diabaikan);
   - atau, jika tetap local-only, tulis eksplisit di README dan
     `docs/spec-mapping.md` bahwa evidence disimpan di luar repo.
6. Tambahkan coverage gate ke CI:
   - `pytest --cov=bmip --cov-report=term --cov-fail-under=40`.
7. Tambahkan `docs/workplan-minggu-ini.md` (salinan dokumen ini) dan
   `.github/PULL_REQUEST_TEMPLATE.md`.
8. Perbarui `README.md`: status final, catatan MLflow pada `dev-up`, daftar
   perintah, dan peringatan alamat tailnet.
9. Jalankan `make ci`, push, buat PR ke `dev`, minta review B, merge squash.
10. Setelah merged: merge `dev` → `main` (fast-forward) dan buat tag
    `v1.0.1-final`. Ini menutup masalah branch default skeleton.

Output:
- PR merged di `dev`, CI hijau.
- `main` = `dev`, tag `v1.0.1-final`.
- `dev-up` berhasil dari kondisi bersih.
- `docs/spec-mapping.md` dan `ARCHITECTURE.md` ada kembali.

Acceptance:
- `make dev-up` → semua container sehat; `/health/ready` `{"lake":true,"serving":true}`.
- `make ci` hijau dan coverage ≥ 40%.
- Tidak ada file `.env`, key, atau sertifikat yang ter-commit.
- `git status` bersih setelah merge.

---

#### A2. Backfill Binance
**Estimasi:** 5 jam (implementasi) + run background  
**Dependensi:** A1 merged  
**Branch:** `feat/a2-backfill-binance`

Lingkup:
- Rentang default: **2026-11-10 s/d 2026-12-11** (menyesuaikan ketersediaan
  Binance Vision dan disk).
- Simbol: `BTCUSDT`, `ETHUSDT`, `BNBUSDT`, `SOLUSDT`, `XRPUSDT`.
- Sumber: Binance Vision daily aggTrades (dan klines bila diperlukan untuk
  label).

Langkah:
1. Buat `scripts/backfill_binance.py`:
   - argumen `--start`, `--end`, `--symbols`, `--resume`, `--dry-run`,
     `--max-days`;
   - memanggil `python -m bmip.ingestion.cli market --vision <tanggal>`;
   - retry 3x dengan backoff, jeda antar-hari, lanjut jika satu hari gagal;
   - menulis manifest `evidence/backfill/binance_<timestamp>.json`
     (hari, simbol, baris, checksum, status);
   - idempoten: hari yang checksum-nya sama tercatat `skipped_identical`.
2. Jalankan backfill; simpan log.
3. Verifikasi:
   - jumlah baris bronze per hari > 0 untuk semua simbol;
   - total baris mendekati jumlah sumber;
   - jalankan ulang 2 hari → `skipped_identical`;
   - tidak ada duplikat di silver.

Acceptance:
- Semua hari dalam rentang punya data.
- Replay ulang tidak menambah baris.
- Manifest evidence lengkap.
- Tidak ada kegagalan yang tidak dijelaskan.

---

#### A3. Backfill Bluesky + perbaikan ingestion live
**Estimasi:** 6 jam  
**Dependensi:** A2 merged  
**Branch:** `feat/a3-backfill-bluesky`

Lingkup:
- Backfill historis Bluesky per topik: `BTC`, `ETH`, `BNB`, `SOL`, `XRP`,
  plus query pasar umum.
- Perbaiki kegagalan live `no valid social posts`.

Langkah:
1. Buat `scripts/backfill_bluesky.py`:
   - argumen `--start`, `--end`, `--window` (default 1 jam),
     `--topics`, `--max-pages`, `--resume`, `--dry-run`;
   - memanggil `iter_bluesky_search` per jendela waktu dan per query topik;
   - deduplikasi `post_key`; batas laju 1 request/detik; retry 429/5xx;
   - manifest `evidence/backfill/bluesky_<timestamp>.json`.
2. Perbaiki jalur live di `src/bmip/ingestion/cli.py` / `pipeline.py`:
   - jika tidak ada post valid, keluar dengan status `skipped_no_posts`
     (exit 0) dan tulis metrik, bukan `ValueError`;
   - tambah retry dan fallback ke jendela backfill terakhir;
   - perluas query/filter bahasa agar tidak menghasilkan nol.
3. Jalankan backfill minimal 7 hari terakhir; verifikasi jumlah post,
   sebaran per topik, dan coverage sentimen.

Acceptance:
- Backfill menghasilkan post valid dan dapat diproses menjadi silver.
- Tidak ada duplikat `post_key`.
- Live run tidak lagi gagal keras saat Bluesky kosong.
- Manifest evidence lengkap.

---

#### A4. Reprocess backfill dan refresh serving
**Estimasi:** 4 jam  
**Dependensi:** A3 merged  
**Branch:** `chore/a4-reprocess-refresh`

Langkah:
1. Untuk rentang backfill, jalankan:
   - `make ingest-once` / replay bila perlu;
   - `make stream-once` untuk data stream;
   - `make gold`;
   - `make serving`.
2. Pastikan 25 trade live yang tertunda ikut masuk gold/serving.
3. Verifikasi hitungan serving:
   - `python scripts/serve_load.py --counts`;
   - `market_hourly`, `sentiment_hourly`, `predictions` bertambah;
   - freshness tidak lagi `stale` untuk data yang baru.
4. Simpan bukti hitungan sebelum/sesudah.

Acceptance:
- Data backfill terlihat di dashboard.
- Freshness sesuai SLO untuk data baru.
- Tidak ada duplikat setelah reprocess.

---

### B — Enrichment teks (Hari 3–4)

#### B1. Sentimen per topik
**Estimasi:** 7 jam  
**Dependensi:** A4 merged  
**Branch:** `feat/b1-topic-sentiment`

Desain:
- Topik = simbol: `BTCUSDT`, `ETHUSDT`, `BNBUSDT`, `SOLUSDT`, `XRPUSDT`,
  plus `MARKET` untuk post yang tidak menyebut simbol.
- Satu post boleh masuk beberapa topik (multi-label).
- Aturan pencocokan:
  - cashtag (`$BTC`) → confidence 1.0;
  - hashtag (`#bitcoin`, `#btc`) → 0.9;
  - kata kunci dengan word-boundary (`bitcoin`, `ethereum`, `solana`,
    `ripple`, `binance coin`) → 0.7;
  - alias Indonesia/Inggris secukupnya.
- Simpan mapping di tabel baru `silver.social_post_topic`
  (`post_key`, `topic`, `match_type`, `confidence`, `event_date`).
- Agregasi jam-jam:
  `gold.mart_sentiment_topic` dengan
  `post_count`, `unique_authors`, `mean_sentiment`,
  `positive_share`, `negative_share`, `neutral_share`,
  `engagement_per_post`, `top_hashtags`, `sentiment_model_version`.
- Pertahankan `mart_sentiment` lama untuk kompatibilitas.

Langkah:
1. Buat `src/bmip/transform/topics.py` + unit test.
2. Tambah skema Iceberg dan writer untuk `silver.social_post_topic`.
3. Tambah model dbt: `stg_social_post_topic`, `int_social_sentiment_topic_1h`,
   `mart_sentiment_topic`, dan schema tests.
4. Backfill ulang rentang data agar tabel topik terisi.
5. Tambah endpoint `GET /v1/sentiment/topics?symbol=&from=&to=`.
6. Tambah panel dashboard "Sentimen per Topik".

Acceptance:
- ≥ 95% post punya minimal satu topik atau `MARKET`.
- dbt tests hijau (accepted values, not null, counts konsisten).
- Endpoint mengembalikan data per topik; dashboard menampilkan.
- Tidak ada post yang terhitung dua kali dalam agregat yang sama.

---

#### B2. Konteks penyebab naik/turun harga
**Estimasi:** 8 jam  
**Dependensi:** B1 merged  
**Branch:** `feat/b2-price-context`

Desain:
- Modul `src/bmip/transform/context.py`, **rule-based deterministik**
  (default, offline). LLM opsional di belakang flag, tidak wajib.
- Kategori penyebab:
  `regulation`, `etf_institutional`, `macro`, `security_incident`,
  `technical`, `adoption`, `tokenomics`, `exchange`, `sentiment_hype`, `other`.
- Arah: `bullish`, `bearish`, `neutral`.
- Per post: `cause_category`, `cause_direction`, `context_keywords`,
  `confidence`, `model_version` (`rules-v1`).
- Tabel `silver.social_context`.
- Agregasi:
  - `gold.mart_context_hourly` per `window_start`, `topic`, `category`,
    `direction`, `post_count`, `share`, `top_keywords`;
  - `gold.mart_context_price_link` per `window_start`, `symbol`,
    `next_1h_return`, `price_move` (`up`/`down`/`flat`),
    `dominant_cause_up`, `dominant_cause_down`.
- Hubungan waktu: konteks jam `t` dihubungkan ke return jam `t+1`
  (point-in-time, tanpa kebocoran).

Langkah:
1. Buat taksonomi + aturan di `context.py`; unit test dengan fixture teks.
2. Tambah tabel silver + writer Iceberg.
3. Tambah model dbt dan tests.
4. Backfill ulang rentang data.
5. Tambah endpoint `GET /v1/context/latest` dan `GET /v1/context/causes`.
6. Tambah panel dashboard "Konteks Penyebab Pergerakan" (tabel top cause
   saat harga naik vs turun).

Acceptance:
- ≥ 90% post mendapat kategori (sisanya `other`).
- Label hanya dari daftar yang disetujui.
- Tabel korelasi up/down terisi dan bisa dijelaskan.
- Endpoint dan dashboard menampilkan data.
- Tidak ada PII baru yang tersimpan.

---

#### B3. Fitur Feast dan `mart_ml`
**Estimasi:** 4 jam  
**Dependensi:** B2 merged  
**Branch:** `feat/b3-features`

Langkah:
1. Tambah feature view `sentiment_topic_1h` (entity `symbol`, topik = simbol)
   dengan fitur:
   `topic_sent_mean_1h`, `topic_sent_pos_share`, `topic_sent_neg_share`,
   `topic_post_count_1h`, `topic_engagement_1h`.
2. Tambah feature view `context_1h` dengan share kategori utama:
   `ctx_regulation_1h`, `ctx_etf_1h`, `ctx_macro_1h`,
   `ctx_security_1h`, `ctx_technical_1h`, `ctx_adoption_1h`,
   `ctx_bull_share_1h`, `ctx_bear_share_1h`.
3. Update `mart_ml` agar memuat fitur baru.
4. Jalankan `c3b_feast_build`, `c3b_feast_apply`, `c3b_parity`.

Acceptance:
- Feature view terdaftar dan materialized.
- Parity offline/online lulus.
- `mart_ml` berisi kolom baru tanpa null massal.
- Feature age sesuai SLO.

---

### C — ML, serving, API, dashboard (Hari 5–6)

#### C1. Retrain mingguan yang terverifikasi
**Estimasi:** 5 jam  
**Dependensi:** B3 merged  
**Branch:** `feat/c1-weekly-retrain`

Catatan: jadwal sudah ada (`train-volatility`, `cron "0 2 * * 0"`). Task ini
memverifikasi, mengeraskan, dan membuktikan, bukan membuat dari nol.

Langkah:
1. Pastikan `train-volatility` memakai fitur topik + konteks.
2. Jalankan manual sekali; simpan run MLflow, metrik E1/E2, metrik per simbol,
   keputusan gate, dan versi champion.
3. Tambah pengaman:
   - alert/notifikasi jika tidak ada training sukses > 8 hari;
   - runbook `docs/runbooks/retraining.md`;
   - catat jadwal, zona waktu, dan cara trigger manual.
4. Pastikan prediksi 5 simbol terisi setelah training.
5. Bukti: `evidence/ml/train-weekly_<timestamp>.json`.

Acceptance:
- Jadwal aktif dan terbukti.
- Manual run sukses; champion/challenger tercatat.
- Prediksi baru tersedia di serving.
- Alert dan runbook ada.

---

#### C2. Serving, API, dan kontrak
**Estimasi:** 6 jam  
**Dependensi:** C1 merged  
**Branch:** `feat/c2-serving-api`

Langkah:
1. Tambah tabel serving:
   - `serving.sentiment_topic_hourly`;
   - `serving.context_hourly`;
   - `serving.context_price_link`.
2. Update `src/bmip/serving/loader.py` dan `repository.py` (upsert idempoten).
3. Tambah model Pydantic + router:
   - `/v1/sentiment/topics`;
   - `/v1/context/latest`;
   - `/v1/context/causes`.
4. Perbarui `contracts/openapi.json` dan contract test.
5. Tambah freshness untuk dataset baru.

Acceptance:
- Endpoint `200` dengan data nyata.
- OpenAPI cocok dengan implementasi.
- Loader idempoten (jalankan dua kali, hitungan sama).
- Contract test lulus.

---

#### C3. Dashboard
**Estimasi:** 5 jam  
**Dependensi:** C2 merged  
**Branch:** `feat/c3-dashboard`

Langkah:
1. Tambah tab/panel:
   - "Sentimen per Topik": line chart + tabel per simbol;
   - "Konteks Pergerakan": top cause saat naik vs turun, kata kunci dominan.
2. Tangani empty state dan data stale.
3. Tambah test analytics/dashboard.

Acceptance:
- Dashboard memuat tanpa error.
- Semua panggilan API internal `200`.
- Panel baru menampilkan data backfill.
- Screenshot evidence tersimpan.

---

#### C4. Promosi model live dan clean clone
**Estimasi:** 5 jam  
**Dependensi:** C3 merged  
**Branch:** `feat/c4-promotion`

Langkah:
1. Implementasikan jalur live accept/archive champion (bukan hanya fixture).
2. Seed registry pada clean clone (atau dokumentasikan bootstrap-nya).
3. Uji: promote → aliases berubah → API `/v1/model/latest` konsisten.
4. Uji clean clone: volume baru, replay, gold, serving, dashboard.
5. Bukti JSON + catatan deviasi bila ada.

Acceptance:
- Promosi live terbukti.
- Clean clone punya model dan prediksi.
- Tidak ada regresi pada gate.

---

### D — Hardening, verifikasi, rilis (Hari 7–8)

#### D1. DQ dan observability untuk data baru
**Estimasi:** 6 jam  
**Dependensi:** C4 merged  
**Branch:** `chore/d1-quality-observability`

Langkah:
1. Tambah GX suite + dbt tests untuk:
   - `social_post_topic`, `mart_sentiment_topic`;
   - `social_context`, `mart_context_hourly`, `mart_context_price_link`.
2. Tambah freshness SLO untuk sentimen topik dan konteks.
3. Tambah metrik Prometheus + panel Grafana + alert.
4. Selesaikan `gold-market-lag`: perbaiki threshold atau dokumentasikan
   sebagai keterbatasan dengan bukti.
5. Tambah runbook alert baru.

Acceptance:
- Semua suite baru lulus.
- Dashboard observability menampilkan metrik baru.
- Alert punya runbook.
- Tidak ada critical failure tak dijelaskan.

---

#### D2. Hardening empat node
**Estimasi:** 6 jam  
**Dependensi:** D1 merged  
**Branch:** `chore/d2-four-node`

Langkah:
1. Firewall + hosts `*.bmip.local` di N1–N4 (butuh shell elevated).
2. Ukur RAM/disk N3 dan N4; catat di `docs/runbooks/node-profiles.md`.
3. Jalankan uji ACL user-plane (`tag:bmip-user -> n1:443`) dan simpan bukti.
4. Nyalakan `make stream` agar target `stream-processor:9101` up.
5. Dokumentasikan N1 sebagai SPOF + mitigasi.
6. Restore Marquez di N3 bila diperlukan.

Acceptance:
- Semua node lolos health check.
- ACL allow/deny terbukti.
- Tidak ada target Prometheus yang down tanpa penjelasan.
- SPOF terdokumentasi.

---

#### D3. Benchmark dan fault injection
**Estimasi:** 5 jam  
**Dependensi:** D2 merged  
**Branch:** `chore/d3-benchmark`

Langkah:
1. Pulihkan/buat ulang skrip yang dihapus:
   `c3d_b1_b2_probe.py`, `w2d_benchmark.py`, `c3d_faults.py`,
   `c3d_cold_cache.py`.
2. Jalankan B1/B2, cold cache, dan matriks fault.
3. Untuk disk fill: gunakan volume terisolasi, bukan host.
4. Catat hasil dan deviasi.

Acceptance:
- Matriks hasil lengkap.
- Deviasi (disk fill, cold cache) dijelaskan.
- Evidence tersimpan.

---

#### D4. Verifikasi akhir dan rilis
**Estimasi:** 5 jam  
**Dependensi:** D3 merged  
**Branch:** `chore/d4-release`

Langkah:
1. Clean clone dari `dev`; jalankan `make dev-up`, replay, stream, gold,
   serving, dashboard.
2. Jalankan `make ci`, `make test-cov`, `make e2e-smoke`, load test.
3. Perbarui `docs/spec-mapping.md`, README, dan evidence index.
4. PR final ke `dev`; review A + B; merge.
5. Merge `dev` → `main`; tag `v1.1-topic-context`; buat release notes.
6. Demo dari N1 (dashboard + API + katalog).

Acceptance:
- Clean clone PASS.
- CI hijau, coverage ≥ 40%.
- `main` = `dev`; tag baru ada.
- Demo berjalan.

---

## 5. Jadwal harian (sekuensial)

| Hari | Tanggal | Pemilik | Pekerjaan | Gate akhir hari |
|---|---|---|---|---|
| 1 | Sab 12 Des | A | A1 GitHub + `dev-up`; mulai A2 | PR A1 merged; `dev-up` sehat |
| 2 | Min 13 Des | A | A2 verifikasi; A3 backfill Bluesky + live; A4 refresh | PR A2–A4 merged; data backfill terlihat |
| 3 | Sen 14 Des | B | B1 sentimen per topik | PR B1 merged; dbt tests hijau |
| 4 | Sel 15 Des | B | B2 konteks penyebab; B3 Feast | PR B2–B3 merged; parity lulus |
| 5 | Rab 16 Des | C | C1 retrain mingguan | PR C1 merged; run MLflow ada |
| 6 | Kam 17 Des | C | C2 serving/API; C3 dashboard | PR C2–C3 merged; endpoint `200` |
| 7 | Jum 18 Des | C/D | C4 promosi; D1 DQ/observability | PR C4–D1 merged |
| 8 | Sab 19 Des | D | D2 four-node; D3 benchmark; D4 rilis | PR D2–D4 merged; tag `v1.1` |
| 9 | Min 20 Des | cadangan | Buffer, perbaikan, demo ulang | Semua gate hijau |

Catatan:
- Jika Hari 1–2 meleset, Hari 9 dipakai; jangan memotong B/C/D.
- Backfill dan training boleh berjalan di background, tetapi merged PR tetap
  sekuensial.
- Beban A = 21 jam, B = 19 jam, C = 21 jam, D = 22 jam. Tidak harus rata;
  yang penting urutan.

---

## 6. Spesifikasi teknis tambahan

### 6.1 Backfill

| Aspek | Keputusan |
|---|---|
| Binance | Binance Vision daily aggTrades, 5 simbol, rentang 2026-11-10..2026-12-11 |
| Bluesky | `searchPosts` per jendela 1 jam, per topik, cursor, dedup `post_key` |
| Idempotensi | checksum batch + `skipped_identical`; Iceberg partition overwrite |
| Resume | state file `data/backfill/<source>_state.json` |
| Bukti | manifest JSON per run + log |
| Batas | hormati rate limit; hentikan jika disk < 20% |

### 6.2 Retrain mingguan

| Aspek | Keputusan |
|---|---|
| Jadwal | Minggu 02:00 UTC (sudah ada) |
| Data | `gold.mart_ml` termasuk fitur topik + konteks |
| Eksperimen | E1 (market-only) vs E2 (market + sentimen/topik/konteks) |
| Gate | MAE membaik ≥ 5%, RMSE tidak memburuk > 5% |
| Output | MLflow run, metrik per simbol, champion alias, prediksi serving |
| Pengaman | alert jika tidak ada run sukses > 8 hari |
| Runbook | `docs/runbooks/retraining.md` |

### 6.3 Sentimen per topik

| Aspek | Keputusan |
|---|---|
| Topik | BTCUSDT, ETHUSDT, BNBUSDT, SOLUSDT, XRPUSDT, MARKET |
| Multi-label | Ya; satu post bisa beberapa topik |
| Sumber sinyal | cashtag, hashtag, kata kunci |
| Agregat | per jam per topik: count, mean, positive/negative/neutral share, engagement |
| Kompatibilitas | `mart_sentiment` lama tetap ada |
| API | `/v1/sentiment/topics` |
| Dashboard | panel "Sentimen per Topik" |

### 6.4 Konteks penyebab

| Aspek | Keputusan |
|---|---|
| Metode | rule-based deterministik; LLM opsional |
| Kategori | regulation, etf_institutional, macro, security_incident, technical, adoption, tokenomics, exchange, sentiment_hype, other |
| Arah | bullish / bearish / neutral |
| Output | kategori, arah, kata kunci, confidence, versi model |
| Agregat | per jam per topik + korelasi dengan return jam berikutnya |
| API | `/v1/context/latest`, `/v1/context/causes` |
| Dashboard | panel "Konteks Penyebab Pergerakan" |

---

## 7. Definition of Done global

- [ ] `make ci` hijau dan coverage ≥ 40% di CI.
- [ ] PR direview minimal 1 orang dan merged ke `dev`.
- [ ] Tidak ada secret, `.env`, key, atau sertifikat ter-commit.
- [ ] Evidence dibuat, bisa dibuka, dan tercatat di index.
- [ ] Dokumen/runbook diperbarui.
- [ ] Migrasi bersifat aditif dan punya rollback.
- [ ] Dataset baru punya DQ suite, freshness SLO, katalog, dan lineage.
- [ ] Dashboard dan API menampilkan data baru.
- [ ] Clean clone berhasil.
- [ ] `main` = `dev`; tag rilis baru ada.
- [ ] Demo dari N1 berhasil.

---

## 8. Traceability: temuan audit → task

| # | Temuan | Task |
|---|---|---|
| 1 | `main` skeleton | A1, D4 |
| 2 | Tag `v1.0-demo` basi | A1, D4 |
| 3 | Laporan final | **dikecualikan** |
| 4 | Evidence dihapus/di-ignore | A1 + semua task |
| 5 | 43 skrip bukti dihapus | A1, D3 |
| 6 | `ARCHITECTURE.md`/`spec-mapping` dihapus | A1 |
| 7 | `dev-up` rusak | A1 |
| 8 | Review PR nol | Aturan review |
| 9 | Coverage tidak digerbang | A1 |
| 10 | Four-node partial | D2 |
| 11 | ML live promotion/clean clone | C4 |
| 12 | DQ live critical | D1 |
| 13 | Fault/benchmark partial | D3 |
| 14 | Sosial live gagal | A3 |
| 15 | Data stale, gold/serving tertunda | A4 |
| 16 | GX Data Docs static | D1 |
| 17 | Tailnet IP di repo publik | A1 (keputusan) |
| 18 | `Spek.md` tidak ada | A1 (spec-mapping) |
| 19 | Backfill Binance/Bluesky | A2, A3 |
| 20 | Retrain mingguan | C1 |
| 21 | Sentimen per topik | B1 |
| 22 | Konteks penyebab | B2 |

---

## 9. Risiko dan mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Bluesky rate limit / hasil nol | Backfill lambat | Jendela 1 jam, retry, fallback fixture, hentikan dengan status bersih |
| Binance Vision tidak lengkap | Gap data | Skip + catat; lanjut hari lain; manifest |
| Disk penuh | Stack mati | Monitor; batasi rentang; hapus cache replay |
| dbt model baru memecahkan mart lama | Dashboard kosong | Model aditif; `--select`; test; rollback |
| MLflow tidak siap | API unhealthy | Overlay ML di `dev-up`; healthcheck; retry |
| Schema migration | Data lama hilang | Hanya additive; backup; rollback SQL |
| Sequential bottleneck | Target meleset | Buffer Hari 9; P1/P2 dipisah |
| LLM biaya/latensi | Retrain lambat | Default rule-based; LLM opsional |
| IP tailnet publik | Risiko privasi | Pindahkan ke env lokal; contoh di repo |

---

## 10. Rollback

- **Kode:** revert PR (squash commit) → merge ulang.
- **Schema:** migrasi additive; sediakan `down.sql`; drop tabel/kolom baru.
- **Iceberg:** partition overwrite idempoten; restore dari backup.
- **Serving:** upsert per primary key; reload dari gold.
- **Model:** champion alias bisa dikembalikan ke versi sebelumnya.
- **Data:** `backups/*.dump` tersedia; jangan `down -v` tanpa izin.

---

## 11. Perintah verifikasi

```bash
# Repo
make ci
make test-cov
git status --short

# Stack
make dev-up
make doctor
curl -s http://127.0.0.1:8000/health/ready

# Data
make ingest-once
make ingest-live
make stream-once
make gold
make serving
python scripts/serve_load.py --counts

# ML
python scripts/c3b_feast_build.py
python scripts/c3b_feast_apply.py
python scripts/c3b_parity.py
python scripts/c3b_drift.py
python scripts/c3b_promotion_check.py

# API
curl -H "X-API-Key: $BMIP_API_KEY" \
  "http://127.0.0.1:8000/v1/sentiment/topics?symbol=BTCUSDT"
curl -H "X-API-Key: $BMIP_API_KEY" \
  "http://127.0.0.1:8000/v1/context/latest?symbol=BTCUSDT"

# E2E
make e2e-smoke
```

---

## 12. GitHub finalization (A1) — perintah referensi

> Perintah ini dipakai untuk menjalankan task A1. Ganti nama branch sesuai
> kebutuhan jika pekerjaan diulang.

```bash
git checkout dev
git pull --ff-only origin dev
git checkout -b chore/a1-final-dev

# ... edit file ...

make ci
git add -A
git commit -m "chore(repo): finalize dev baseline for topic-context work"
git push -u origin chore/a1-final-dev

gh pr create --base dev --head chore/a1-final-dev \
  --title "chore(repo): finalize dev baseline for topic-context work" \
  --body "Ringkasan, verifikasi, risiko, rollback."

# setelah CI hijau dan review B:
gh pr merge --squash --delete-branch

# promosikan ke main
git checkout main
git pull --ff-only origin main
git merge --ff-only dev
git push origin main
git tag -a v1.0.1-final -m "BMIP final dev baseline"
git push origin v1.0.1-final
```

File yang diubah di A1:
- `Makefile` (overlay ML di `COMPOSE_DEV`)
- `README.md` (status + quickstart)
- `.github/workflows/ci.yml` (coverage)
- `.gitignore` + `evidence/README.md` + `evidence/index.md`
- `ARCHITECTURE.md` (restore)
- `docs/spec-mapping.md` (tulis ulang)
- `docs/workplan-minggu-ini.md`
- `.github/PULL_REQUEST_TEMPLATE.md`

---

## 13. Keputusan yang dibutuhkan

| # | Keputusan | Rekomendasi |
|---|---|---|
| 1 | Evidence di-track atau local-only? | Track evidence kurasi; runtime diabaikan |
| 2 | Konteks penyebab: rule-based atau LLM? | Rule-based dulu; LLM opsional |
| 3 | Rentang backfill | 2026-11-10..2026-12-11 |
| 4 | Merge `dev` → `main` sekarang? | Ya, di A1 |
| 5 | Tag rilis baru | `v1.0.1-final` (A1), `v1.1-topic-context` (D4) |
| 6 | Alamat tailnet di repo | Ganti dengan placeholder; nilai asli di env lokal |
| 7 | Jadwal retrain | Tetap Minggu 02:00 UTC |

---

## 14. Template handoff

Setiap task diakhiri dengan komentar PR:

```markdown
## Handoff <task-id>

- Status: selesai / partial
- Bukti: <path evidence>
- Verifikasi: <perintah + hasil>
- Deviasi: <jika ada>
- Risiko tersisa: <jika ada>
- Untuk <owner berikutnya>: <langkah pertama>
- Rollback: <perintah>
```

---

## 15. Backlog P1/P2 setelah jalur wajib

| Prioritas | Item | Pemilik | Catatan |
|---|---|---|---|
| P1 | Redaksi IP tailnet + env lokal | A | Keamanan repo publik |
| P1 | GX Data Docs resmi | D | Menggantikan static renderer |
| P1 | Retention produksi (apply) | D | Saat ini dry-run |
| P1 | Benchmark empat node | D | Saat ini hanya satu laptop |
| P1 | Notifikasi Telegram end-to-end | D | Verifikasi delivery |
| P2 | LLM-assisted context | B | Opsional, di belakang flag |
| P2 | Topik naratif (ETF, regulasi) | B | Di luar 5 simbol |
| P2 | Auto-remediation alert | D | Nice to have |
| P2 | Dashboard mobile layout | C | Nice to have |
