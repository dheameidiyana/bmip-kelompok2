# Skrip Demo BMIP — TBP Advanced Data Platform Engineering

**Durasi total:** 10:00 (empat segmen, masing-masing 2:30)  
**Format:** rekaman layar masing-masing anggota + voice-over Bahasa Indonesia semiformal, istilah teknis tetap Inggris  
**Baseline:** commit yang sedang berjalan di keempat node (di N4: `9cd299a`, branch `dev`; cek `git rev-parse --short HEAD` di node yang direkam). Jangan checkout ulang atau redeploy saat rekaman.  
**Urutan rekaman dan penggabungan:** Anin (N1) → Vio (N2) → Dhea (N3) → Lois (N4). Rekam berurutan agar `X-Request-ID: demo-anin-01` dari Anin sudah masuk Loki saat Lois merekam.

> Prinsip demo: **tunjukkan sistem yang hidup**, bukan slide teori. Setiap klaim diucapkan sambil menampilkan layar yang membuktikannya. Jangan menampilkan nilai secret di layar.

---

## 1. Pembagian waktu

| Waktu | Durasi | Anggota | Node | Fokus | Requirement Spek yang dibuktikan |
|---|---:|---|---|---|---|
| 00:00–02:30 | 2:30 | **Anin** | N1 | Edge, storage, query: health 4 node, ingestion idempoten, stream/event-time, MinIO/Iceberg, API | F-01, F-02, F-04, F-05, F-06, F-07, F-10, sebagian F-16/F-18 |
| 02:30–05:00 | 2:30 | **Vio** | N2 | Orchestration, quality gate, ML experiment/registry, inference | F-02, F-03, F-06, F-08, F-11, F-12 |
| 05:00–07:30 | 2:30 | **Dhea** | N3 | Dashboard analitik, catalog, metadata, lineage, governance | F-06, F-09, F-13, F-16 (klasifikasi/PII), F-10 (konsumsi) |
| 07:30–10:00 | 2:30 | **Lois** | N4 | Metrics, logs, alert, RBAC/network, recovery, benchmark, CI, penutup | F-01, F-04, F-14, F-15, F-16, F-17, F-18, F-19, F-20 |

URL langsung per node (port di-bind ke interface Tailscale, **bukan** `localhost`):

| Node | Pemilik | IP Tailscale | Layanan dan port |
|---|---|---|---|
| N1 | Anin | `100.104.169.88` | API `:8000`, MinIO console `:9001`, Lakekeeper `:8181`, stream metrics `:9101`, Traefik `:443` |
| N2 | Vio | `100.104.204.42` | API-2 `:8000`, Prefect `:4200`, MLflow `:5000` |
| N3 | Dhea | `100.95.187.46` | Dashboard `:8501`, Catalog `:8502`, Docs `:8089`, Marquez web `:3002` |
| N4 | Lois | `100.82.255.109` | Prometheus `:9090`, Grafana `:3000`, Alertmanager `:9093`, Pushgateway `:9091`, Loki `:3100` |

Alternatif UI melalui Traefik: `https://app.bmip.local`, `https://catalog.bmip.local`, `https://grafana.bmip.local`, `https://prefect.bmip.local`, `https://mlflow.bmip.local`, `https://minio.bmip.local` (sertifikat lokal `*.bmip.local`).

---

## 2. Aturan aman dan konsistensi

1. **Jangan** menjalankan `docker compose down -v`, `make reset`, prune volume, atau menghapus data. Aksi yang boleh: replay fixture, memanggil API, memicu run Prefect ringan, injeksi metrik alert yang akan dihapus lagi.
2. **Jangan tampilkan secret**: jangan `cat .env`, jangan cetak variabel key. Muat key ke variabel PowerShell dengan perintah di bawah; terminal hanya menampilkan nilai yang aman.
3. Di PowerShell, gunakan `curl.exe` (bukan alias `curl`), atau `Invoke-WebRequest`.
4. Semua command dijalankan dari **root repo** masing-masing laptop (di N1: `E:\5 DABD\project\bmip-kelompok2`). Path repo di N2–N4 sesuaikan.
5. Tidak ada slide teori. Maksimal 1–2 kalimat pembuka per segmen, sisanya aksi di layar.
6. Bila angka historis terlihat `stale`, jelaskan terus terang: itu badge freshness by design karena data demo historis; jangan memalsukan tanggal atau mengubah data.

### Memuat key API ke variabel (lakukan di terminal sebelum rekaman, jangan direkam)

```powershell
$keyLine = Select-String -Path .env -Pattern '^BMIP_API_KEY='
$key = if ($keyLine) { $keyLine.Line.Split('=',2)[1] } else { '' }
$viewerLine = Select-String -Path .env -Pattern '^BMIP_VIEWER_KEY='
$viewer = if ($viewerLine) { $viewerLine.Line.Split('=',2)[1] } else { '' }
```

---

## 3. Pre-flight (di luar 10 menit rekaman)

Lakukan berurutan sebelum merekam:

1. **Nyalakan dan cek node** dengan urutan N1 → N2 → N3 → N4. Pastikan hasil cek di bawah ini `200` semua:
   ```powershell
   foreach ($u in @(
     "http://100.104.169.88:8000/health/ready",
     "http://100.104.204.42:8000/health/ready",
     "http://100.95.187.46:8501/_stcore/health",
     "http://100.82.255.109:9090/-/ready"
   )) {
     try { $r = Invoke-WebRequest -Uri $u -UseBasicParsing -TimeoutSec 20; "$($r.StatusCode)  $u" }
     catch { "ERR  $u" }
   }
   ```
2. **N1:** pastikan stream processor hidup dan metrik `:9101` menjawab. Jika belum:
   ```powershell
   .\.venv\Scripts\python.exe -m bmip.transform.cli stream --follow
   ```
   Biarkan terminal stream berjalan di background selama demo. Cek `curl.exe -s http://100.104.169.88:9101/metrics` menghasilkan `bmip_ingest_events_total`.
3. **N1:** pastikan MinIO console sudah login dan terbuka di `http://100.104.169.88:9001`. Jangan tampilkan halaman login atau kredensial.
4. **N2:** buka `http://100.104.204.42:4200` (Prefect) dan `http://100.104.204.42:5000` (MLflow). Picu satu run ringan, misalnya `infer-volatility`, lewat **Quick run**, lalu tunggu sampai `Completed` agar ada run segar yang bisa ditunjukkan Vio.
5. **N2:** cek inference siap:
   ```powershell
   curl.exe -s -X POST "http://100.104.204.42:8000/v1/predict" -H "X-API-Key: $key" -H "Content-Type: application/json" -d '{\"symbol\":\"BTCUSDT\"}'
   ```
   Pastikan `"status":"ok"` (lihat fallback Vio bila `not_available`).
6. **N3:** buka `http://100.95.187.46:8501` (dashboard) dan `http://100.95.187.46:8502` (catalog). Perbesar jendela browser; zoom 100–110%. Pastikan data termuat.
7. **N4:** buka tab Prometheus targets `http://100.82.255.109:9090/targets`, Grafana `http://100.82.255.109:3000`, Alertmanager `http://100.82.255.109:9093`, dan Grafana Explore `http://100.82.255.109:3000/explore`.
8. **N4:** siapkan terminal hasil test untuk F-18 (boleh dibuka saat segmen Lois):
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q
   ```
   Biarkan baris terakhir `... passed` terlihat di terminal (jangan tutup).
9. **N4 — pre-trigger alert (WAJIB, lakukan ±4 menit sebelum Lois mulai merekam):**
   ```powershell
   curl.exe -s -X POST --data-binary "bmip_consumer_lag 1500" "http://100.82.255.109:9091/metrics/job/demo-alert/instance/n4"
   $deadline = (Get-Date).AddSeconds(240)
   do {
     Start-Sleep -Seconds 15
     $active = Invoke-RestMethod "http://100.82.255.109:9093/api/v2/alerts" |
       Where-Object { $_.labels.alertname -eq "BmipConsumerLagHigh" }
   } until ($active -or (Get-Date) -gt $deadline)
   $active | Select-Object status, startsAt
   ```
   Pastikan `BmipConsumerLagHigh` sudah aktif di Alertmanager sebelum Lois merekam. Aturan memakai `for: 2m`, jadi tunggu sampai status benar-benar aktif (biasanya 2:15–2:35 setelah injeksi); jangan hanya berpatokan `Start-Sleep 180`. Metrik ini **wajib dihapus** di segmen Lois (bagian 7.5) atau lewat cleanup:
   ```powershell
   curl.exe -s -X DELETE "http://100.82.255.109:9091/metrics/job/demo-alert/instance/n4"
   ```
10. **N4 — pastikan receiver notify hidup dan direktori evidence/alerts bisa ditulis:**
    ```powershell
    docker ps --filter "name=notify" --format "table {{.Names}}\t{{.Status}}"
    New-Item -ItemType Directory -Force -Path evidence\alerts | Out-Null
    Get-ChildItem evidence\alerts
    ```
    Jika container `notify` belum berjalan, nyalakan node 4 lewat `.\scripts\make.ps1 node4-up` dan ulangi langkah 9. `deliveries.jsonl` dibuat otomatis oleh notify saat alert masuk.
11. Semua anggota: tes mikrofon, matikan notifikasi Windows, font terminal 14–16, browser tanpa tab pribadi.

---

## 4. Segmen 1 — Anin (N1), 00:00–02:30

**Tujuan segmen:** membuktikan empat node sehat, data masuk secara idempoten, stream/event-time berjalan, lakehouse MinIO/Iceberg terisi, dan API melayani query dengan benar.

**Pre-open:** terminal PowerShell di root repo, terminal stream (`make stream`/CLI) di window terpisah, browser MinIO console di `http://100.104.169.88:9001` (sudah login), variabel `$key` sudah dimuat.

### 4.1 — 00:00–00:15 — Pembuka dan container N1

**Aksi di layar:**
```powershell
docker ps --format "table {{.Names}}\t{{.Status}}"
```

**Narasi:**
> Halo, ini demo BMIP, platform data end-to-end untuk prediksi volatilitas pasar kripto dengan data pasar dan sentimen Bluesky. Sistem berjalan di empat node lewat Tailscale. Saya Anin di N1, node edge, storage, dan query. Semua yang tampil adalah sistem yang benar-benar berjalan.

**Output yang diharapkan:** container N1 berstatus `Up ... (healthy)` atau `Up ...`; terlihat Traefik, Redpanda, PostgreSQL core, MinIO, Lakekeeper, API, cAdvisor, Promtail.

**Fallback:** jika `docker ps` kosong, hentikan rekaman dan nyalakan node; jangan merekam kondisi mati.

### 4.2 — 00:15–00:35 — Health lintas empat node (F-01)

**Aksi di layar:**
```powershell
foreach ($u in @(
  "http://100.104.169.88:8000/health/ready",
  "http://100.104.204.42:8000/health/ready",
  "http://100.95.187.46:8501/_stcore/health",
  "http://100.82.255.109:9090/-/ready"
)) {
  try { $r = Invoke-WebRequest -Uri $u -UseBasicParsing -TimeoutSec 20; "$($r.StatusCode)  $u" }
  catch { "ERR  $u" }
}
(Invoke-WebRequest "http://100.104.169.88:8000/health/ready" -UseBasicParsing -TimeoutSec 20).Content
```

**Narasi:**
> N1 menjalankan delapan container sehat, termasuk Traefik, Redpanda, PostgreSQL core, MinIO, Lakekeeper, dan API replica satu. Health check keempat node: API N1, API N2, dashboard N3, dan Prometheus N4 semuanya menjawab dua ratus. Body readiness API menunjukkan lake dan serving sama-sama siap.

**Output yang diharapkan:** empat baris `200`, lalu JSON `{"status":"ready","checks":{"lake":true,"serving":true},"instance":"api-1",...}`.

**Fallback:** jika salah satu node bukan `200`, tampilkan pesan error apa adanya dan lewati klaim node tersebut.

### 4.3 — 00:35–00:55 — Replay batch idempoten (F-02, F-03, F-05)

**Aksi di layar:**
```powershell
make ingest-once
```

Jika output pertama masih `succeeded` dan waktu memungkinkan, jalankan sekali lagi untuk memperlihatkan `skipped_identical`. Alternatif tanpa `make`:
```powershell
.\.venv\Scripts\python.exe -m bmip.ingestion.cli market --replay tests\fixtures\binance_agg_trades.jsonl
.\.venv\Scripts\python.exe -m bmip.ingestion.cli social --replay tests\fixtures\bluesky_posts.json
```

**Narasi:**
> Saya replay batch market dan sosial. Ledger mencatat checksum setiap batch. Kalau isi batch sama, statusnya skipped_identical, jadi replay berulang tidak menggandakan baris. Ini membuktikan ingestion idempoten dan aman diulang.

**Output yang diharapkan:** dua blok JSON `{ "market": {...} }` dan `{ "social": {...} }` dengan field `row_count`, `checksum`, `status`. Status ideal: `skipped_identical`; bila `succeeded`, ulangi sekali dan tunjukkan `skipped_identical`.

**Fallback:** jika perintah gagal karena service, tunjukkan pesan error dan lanjut ke metrik stream; jangan mengklaim idempotensi bila tidak terlihat.

### 4.4 — 00:55–01:20 — Stream processor, metrik, event-time (F-04, F-05)

**Aksi di layar:**
```powershell
curl.exe -s http://100.104.169.88:9101/metrics |
  Select-String "bmip_(ingest_events_total|duplicate_total|quarantine_total|consumer_lag|freshness_seconds)"
$j = Get-Content evidence\faults\C3D_clock_20261218T115051Z.json -Raw | ConvertFrom-Json
"future_rejected=$($j.detail.future_rejected) late_accepted=$($j.detail.late_accepted) reason=$($j.detail.future_reason)"
```

**Narasi:**
> Stream processor hidup dan membaca topic market.trades terus-menerus tanpa trigger manual. Metrik di port 9101 memperlihatkan event masuk, consumer lag, freshness, duplikat, dan karantina. Untuk event-time, kami memakai watermark max event time dikurangi dua menit dan koreksi bar maksimal tiga puluh menit. Pada uji fault, event bertimestamp masa depan ditolak dan masuk karantina, sedangkan event terlambat tetap diterima dan memperbarui menit yang benar.

**Output yang diharapkan:** baris metrik `bmip_ingest_events_total`, `bmip_consumer_lag`, `bmip_freshness_seconds`, dan lainnya; lalu `future_rejected=True late_accepted=True reason=future_event`.

**Fallback:** jika metrik stream kosong, tampilkan terminal stream yang sedang berjalan dan log JSON-nya; jangan mengarang angka.

### 4.5 — 01:20–01:40 — MinIO dan Iceberg (F-06, F-07)

**Aksi di layar:** buka browser MinIO console `http://100.104.169.88:9001` → Object Browser. Tunjukkan bucket `lakehouse`, `backups`, `quarantine` (dan `artifacts`, `docs`), lalu buka `lakehouse/warehouse` sehingga terlihat namespace `bronze.db`, `silver.db`, `gold.db` atau objek Parquet di dalamnya. Tidak perlu membuka file satu per satu.

**Narasi:**
> Semua layer medallion ada di MinIO: bronze untuk data mentah, silver tervalidasi, gold terkurasi. Formatnya Iceberg dan Parquet, dengan Lakekeeper sebagai REST catalog. Iceberg memberi snapshot, overwrite partisi yang idempoten, dan replay yang aman. Bucket quarantine menyimpan data yang ditolak.

**Output yang diharapkan:** terlihat bucket dan struktur `warehouse` dengan namespace layer.

**Fallback:** jika MinIO console tidak terbuka, jalankan `docker ps` untuk menunjukkan `bmip-minio-1` healthy, lalu lanjut ke API; jangan menampilkan kredensial.

### 4.6 — 01:40–02:20 — Query API: sukses, error invalid, tanpa key (F-10, F-16)

**Aksi di layar (satu perintah demi satu perintah):**
```powershell
curl.exe -s -i -H "X-API-Key: $key" -H "X-Request-ID: demo-anin-01" "http://100.104.169.88:8000/v1/market/latest?symbol=BTCUSDT"
curl.exe -s -i -H "X-API-Key: $key" "http://100.104.169.88:8000/v1/market/latest?symbol=NOPEUSDT"
curl.exe -s -o NUL -w "no-key=%{http_code}`n" "http://100.104.169.88:8000/v1/market/latest?symbol=BTCUSDT"
```

**Narasi:**
> Sekarang Query API. Tanpa API key hasilnya empat ratus satu. Dengan key, market latest mengembalikan dua ratus, header X-Data-Source lake, X-Data-Stale false, dan X-Request-ID demo-anin-01 yang nanti dilacak di Loki. Symbol tidak dikenal ditolak dengan empat ratus problem JSON berisi request id. API ini punya tiga puluh dua operasi read-only dan menjadi jalur tunggal dashboard ke data.

**Output yang diharapkan:** respons pertama `HTTP/1.1 200 OK`, header `x-data-source: lake`, `x-data-stale: false`, `x-request-id: demo-anin-01`, body JSON berisi `data` BTCUSDT. Respons kedua `400` dengan `application/problem+json` dan `request_id`. Respons ketiga `no-key=401`.

**Fallback:** jika `/v1/market/latest` error, tampilkan body error; jangan mengklaim `200`.

### 4.7 — 02:20–02:30 — Handoff ke Vio

**Aksi di layar:** tetap di terminal, tidak perlu berpindah.

**Narasi:**
> Data sudah masuk, tersimpan, dan bisa dibaca lewat API. Berikutnya Vio di N2 menunjukkan orkestrasi, quality gate, dan model.

---

## 5. Segmen 2 — Vio (N2), 02:30–05:00

**Tujuan segmen:** membuktikan batch scheduling dan transformasi lewat Prefect, quality gate GX, eksperimen/registry MLflow, dan inference lewat API.

**Pre-open:** tab Prefect `http://100.104.204.42:4200` (halaman Deployments dan run yang baru selesai), tab MLflow `http://100.104.204.42:5000`, terminal dengan `$key` sudah dimuat.

### 5.1 — 02:30–02:42 — Pembuka dan role N2

**Aksi di layar:** tab Prefect sudah di depan; terminal di samping.

**Narasi:**
> Saya Vio di N2, node processing, orkestrasi, dan ML. Saya akan menunjukkan Prefect, Great Expectations, MLflow, dan inference. API replica dua juga berjalan di node ini.

**Output yang diharapkan:** Prefect UI termuat dan menampilkan deployment.

**Fallback:** jika Prefect UI belum termuat, muat ulang sekali; bila tetap gagal, buka API `/api/health` di terminal sebagai bukti service hidup dan lanjut.

### 5.2 — 02:42–03:12 — Prefect: deployment, jadwal, run manual (F-02, F-03)

**Aksi di layar:**
1. Di Prefect UI, buka **Deployments**. Tunjukkan daftar 9 deployment: `harvest-social`, `transform-silver`, `transform-gold`, `refresh-feast`, `infer-volatility`, `train-volatility`, `drift-report`, `backfill-gold`, `compact_iceberg`.
2. Tunjukkan kolom schedule: beberapa punya jadwal berkala; `backfill-gold` tanpa jadwal (manual).
3. Buka run terbaru `infer-volatility` (atau `transform-silver`) yang sudah `Completed`; klik salah satu task untuk memperlihatkan log dan durasi.

**Narasi:**
> Prefect mendaftarkan sembilan deployment. Sebagian terjadwal, seperti harvest social, transform silver dan gold, refresh Feast, inferensi per jam, training mingguan, drift, dan compact Iceberg. Backfill gold tidak terjadwal sehingga bisa dipicu manual. Ini run yang baru selesai, state-nya Completed; log tiap task, durasi, dan retry tercatat di UI. Transformasi berjalan incremental dari raw ke curated dan memakai business key.

**Output yang diharapkan:** 9 deployment terlihat, minimal satu run `Completed`, log task terbuka.

**Fallback:** jika run baru belum `Completed`, buka run sukses terakhir; sebutkan bahwa run manual tadi sedang berjalan di background. Jangan menampilkan halaman error.

### 5.3 — 03:12–03:42 — Quality gate GX dan bukti blokir (F-08)

**Aksi di layar:**
```powershell
$r = Get-Content evidence\dq\dq_report_20261215T143819Z.json -Raw | ConvertFrom-Json
"status=$($r.status) suites=$($r.suites.Count) rules=$(($r.suites | ForEach-Object { $_.rules }).Count) critical=$($r.critical_failures) warning=$($r.warning_failures)"
$r.suites | Select-Object suite, rows, status | Format-Table -AutoSize
$d = Get-Content evidence\faults\C3D_dq_20261218T114926Z.json -Raw | ConvertFrom-Json
"fault=$($d.status) gate_blocked=$($d.detail.gate_blocked) quarantine=$($d.detail.quarantine_action) case=$($d.detail.case)"
```

**Narasi:**
> Sebelum gold dipublikasikan, Great Expectations menjalankan dua belas suite dengan lima puluh delapan aturan. Statusnya pass: dua belas suite lulus, nol critical failure, nol warning. Gate ini bekerja nyata: pada uji fault, record OHLC yang dikorupsi diblokir oleh critical gate dan dikarantina, jadi data buruk tidak sampai ke gold.

**Output yang diharapkan:** `status=pass suites=12 rules=58 critical=0 warning=0`; tabel 12 suite semuanya `pass`; `fault=PASS gate_blocked=True quarantine=quarantine case=DQ-03`.

**Fallback:** jika file report tidak ditemukan, buka dashboard Dhea bagian Kualitas nanti atau tampilkan `evidence\dq` yang ada; jangan mengarang angka.

### 5.4 — 03:42–04:12 — MLflow: eksperimen dan registry (F-11)

**Aksi di layar:**
1. Buka MLflow UI `http://100.104.204.42:5000` → **Experiments**. Buka eksperimen volatility; tunjukkan daftar run `e1_ridge`, `e2_ridge`, `e1_xgboost`, `e2_xgboost` (atau nama run yang terlihat).
2. Klik salah satu run E2 terbaik; tunjukkan parameter split `70/15/15`, `seed=42`, metrik test MAE/RMSE/directional accuracy, dan artefak model.
3. Buka **Models** → `volatility_model`; tunjukkan versi dengan alias `champion` (dan `challenger`/`archived` bila ada).

**Narasi:**
> Di MLflow, E1 market-only dan E2 dengan fitur sentimen, topik, dan konteks dibandingkan pada test set yang sama. Split-nya kronologis tujuh puluh lima belas lima belas, seed empat puluh dua, tanpa shuffle, dan label diambil dari jam berikutnya. Run menyimpan parameter, metrik MAE dan RMSE, artefak, serta dataset snapshot. Registry volatility_model menyimpan versi dan alias champion; promosi hanya lewat gate, bukan menimpa model lama.

**Output yang diharapkan:** minimal dua run E1/E2 terlihat dengan metrik; halaman model menampilkan `volatility_model` dan alias `champion`.

**Fallback:** jika MLflow UI kosong, gunakan halaman Experiments bawaan atau tampilkan `evidence\ml\train-weekly_*.json` lewat `ConvertFrom-Json`; jangan mengklaim angka tanpa layar.

### 5.5 — 04:12–04:42 — Inference API: valid, malformed (F-12)

**Aksi di layar:**
```powershell
curl.exe -s -i -X POST "http://100.104.204.42:8000/v1/predict" -H "X-API-Key: $key" -H "Content-Type: application/json" -d '{\"symbol\":\"BTCUSDT\"}'
curl.exe -s -o NUL -w "malformed=%{http_code}`n" -X POST "http://100.104.204.42:8000/v1/predict" -H "X-API-Key: $key" -H "Content-Type: application/json" -d '{\"symbol\":\"BTCUSDT\",\"features\":{\"rv_60m\":\"nan-ish\"}}'
```

**Narasi:**
> Untuk inference, saya panggil POST predict untuk BTCUSDT lewat API replica dua. Responsnya dua ratus dengan status ok, nilai prediksi volatilitas, model version, dan feature timestamp. Payload malformed seperti fitur bertipe string ditolak empat ratus dua puluh dua. Prediksi yang valid ditulis ke serving.predictions, dan dashboard nanti membacanya.

**Output yang diharapkan:** respons pertama `HTTP/1.1 200 OK`, body `status:"ok"`, `predicted_rv_next_1h`, `model_version`, `feature_ts`; respons kedua `malformed=422`.

**Fallback:** jika status `not_available`, tampilkan respons apa adanya lalu buka `/v1/model/latest` atau `serving.predictions` di dashboard Dhea; jangan mengklaim prediksi berhasil bila tidak ada nilai.

### 5.6 — 04:42–05:00 — Handoff ke Dhea

**Aksi di layar:** tetap di terminal.

**Narasi:**
> Jadi orkestrasi, gate kualitas, eksperimen, dan inference berjalan. Berikutnya Dhea di N3 menunjukkan dashboard dan katalog data.

---

## 6. Segmen 3 — Dhea (N3), 05:00–07:30

**Tujuan segmen:** membuktikan dashboard membaca serving lewat API secara dinamis, menampilkan metrik bisnis, filter, freshness, dan ML; serta katalog menyediakan ownership, klasifikasi, retensi, schema, lineage, dan governance.

**Pre-open:** tab dashboard `http://100.95.187.46:8501` dan catalog `http://100.95.187.46:8502`; browser lebar, zoom 100–110%.

### 6.1 — 05:00–05:10 — Pembuka dan role N3

**Aksi di layar:** tampilkan dashboard di depan.

**Narasi:**
> Saya Dhea di N3, node governance dan UI. Saya tunjukkan dashboard analitik dan katalog data yang membaca serving lewat API.

### 6.2 — 05:10–06:15 — Dashboard Streamlit: KPI, filter, sentimen, konteks, kualitas (F-13, F-10)

**Aksi di layar:**
1. Di sidebar: pilih **Symbol `BTCUSDT`**; tunjukkan **Rentang waktu** `Semua data`, lalu ganti ke `14 hari` dan kembali ke `Semua data` (memperlihatkan filter bekerja).
2. Tab **Ringkasan**: tunjukkan empat kartu metrik (Harga terakhir, Volatilitas 1 jam, Sentimen pasar, Prediksi berikutnya), chip freshness/quality/katalog/instance, grafik performa ternormalisasi, dan tabel 5 symbol.
3. Klik tab **Sentimen**: tunjukkan grafik Sentimen per jam; scroll ke **Sentimen per Topik**, pilih topik `BTCUSDT`, tunjukkan grafik dan caption post count/mean/versi; tunjukkan tabel ringkasan per simbol.
4. Klik tab **Konteks**: tunjukkan tabel **Top cause saat harga naik vs turun · BTCUSDT**, tabel **Konteks terbaru**, dan **Kata kunci dominan**.
5. Klik tab **Kualitas**: tunjukkan kartu Status, Critical, Warning, Run; tunjukkan tabel Freshness. Jelaskan badge `stale` jika muncul.

**Narasi:**
> Dashboard Streamlit membaca API serving secara dinamis. Di sidebar ada dua filter: symbol dan rentang waktu; saat rentang diganti, angka dan grafik ikut berubah. Ringkasan menampilkan empat metrik bisnis: harga terakhir, volatilitas satu jam, sentimen pasar, dan prediksi berikutnya, ditambah status freshness, kualitas, dan jumlah dataset katalog. Grafik performa dan tabel lima symbol ikut tampil. Di tab Sentimen ada sentimen per jam dan sentimen per topik Bitcoin, dengan ringkasan per simbol beserta versi model VADER. Tab Konteks menampilkan kategori penyebab saat harga naik dan turun, konteks terbaru, serta kata kunci dominan. Tab Kualitas menunjukkan status pass, nol critical failure, dan tabel freshness. Kalau data historis melewati SLO, badge stale muncul sebagai label jujur, bukan error.

**Output yang diharapkan:** dashboard termuat tanpa error; keempat metrik terisi; tab Sentimen/Konteks/Kualitas berisi data dan chart; footer menampilkan `source API · instance ... · version ... · commit ...`.

**Fallback:** jika salah satu tab kosong, tampilkan tab yang berisi dan sebutkan tab lain belum menampilkan data; jangan mengklaim angka yang tidak terlihat.

### 6.3 — 06:15–06:58 — Catalog: dataset, owner, klasifikasi, schema (F-09, F-16)

**Aksi di layar:**
1. Buka `http://100.95.187.46:8502`; tunjukkan sidebar **Actor/Role**.
2. View **Search**: cari `mart_ml` atau `gold`; tunjukkan tabel dataset dengan owner, layer, klasifikasi, retensi, refresh schedule.
3. View **Dataset detail**: pilih `gold.mart_ml`; tunjukkan owner `dhea`, klasifikasi `internal`, retensi 90 hari, refresh schedule, SLA, schema kolom, dan lineage langsung.
4. Ganti dataset ke `bronze.social_post_raw` (restricted, mengandung PII) lalu `silver.social_post` (internal, sudah dipseudonimkan) — tunjukkan klasifikasi dan deskripsinya.
5. View **Lineage**: pilih `gold.mart_ml`; tunjukkan grafik/daftar upstream-downstream dari bronze dan silver sampai gold.

**Narasi:**
> Katalog menampilkan enam belas dataset dengan owner, layer, klasifikasi, retensi, jadwal refresh, dan SLA. Saya buka gold.mart_ml: owner dhea, klasifikasi internal, retensi sembilan puluh hari, skema kolom, dan lineage. Saya juga buka bronze.social_post_raw yang restricted dan mengandung data pribadi; di silver, URI, DID, dan handle sudah diganti dengan HMAC. Di view Lineage terlihat jalur dari bronze ke silver ke gold sampai serving. Metadata dan lineage ini dibaca dari registry dan edge OpenLineage.

**Output yang diharapkan:** detail `gold.mart_ml` lengkap; `bronze.social_post_raw` restricted; `silver.social_post` internal; lineage menampilkan node upstream/downstream.

**Fallback:** jika lineage kosong, tampilkan detail dataset dan view Quality; jangan mengklaim lineage lengkap bila grafik kosong.

### 6.4 — 06:58–07:18 — Quality dan Governance (F-09)

**Aksi di layar:**
1. View **Quality**: tunjukkan status `pass`, failure `0`, dan tabel freshness.
2. View **Governance**: tunjukkan kartu `Dataset 16`, `Gap 0`, `Tanpa owner 0` (atau pesan "Tidak ada gap governance pada registry saat ini").

**Narasi:**
> Di view Quality, statusnya pass dengan nol failure, dan tabel freshness tersedia. Di view Governance, registry berisi enam belas dataset, gap nol, dan tidak ada dataset tanpa owner. Jadi ownership, klasifikasi, retensi, kualitas, dan lineage lengkap.

**Output yang diharapkan:** Quality pass/failure 0; Governance Dataset 16, Gap 0, Tanpa owner 0.

**Fallback:** jika angka berbeda, baca angka yang tampil di layar apa adanya.

### 6.5 — 07:18–07:30 — Handoff ke Lois

**Aksi di layar:** tetap di catalog/dashboard.

**Narasi:**
> Dashboard dan katalog membuktikan data siap dipakai. Terakhir, Lois di N4 menunjukkan observability, alert, keamanan, dan pemulihan.

---

## 7. Segmen 4 — Lois (N4), 07:30–10:00

**Tujuan segmen:** membuktikan metrics dan structured logs, alert end-to-end, RBAC dan pembatasan jaringan, recovery/fault, benchmark, test/CI, lalu menutup demo.

**Pre-open:** tab Prometheus targets, Grafana, Grafana Explore, Alertmanager; terminal dengan `$key` dan `$viewer` sudah dimuat, terminal hasil `pytest -q`, evidence D4 siap, dan alert `BmipConsumerLagHigh` sudah aktif (lihat pre-flight langkah 9).

### 7.1 — 07:30–07:38 — Pembuka dan role N4

**Aksi di layar:** terminal siap.

**Narasi:**
> Saya Lois di N4, node observability dan keamanan. Saya buktikan metrics, structured logs, alert, kontrol akses, dan recovery.

### 7.2 — 07:38–08:00 — Metrics-check: 7 target, 9 metrik pipeline (F-14)

**Aksi di layar:**
```powershell
$env:PROMETHEUS_URL = "http://100.82.255.109:9090"
.\.venv\Scripts\python.exe scripts\w2b_metrics_check.py
```

**Narasi:**
> Skrip metrics-check membaca Prometheus: tujuh dari tujuh target up, yaitu API satu, API dua, stream processor, PostgreSQL exporter, cAdvisor, Pushgateway, dan Prometheus. Metrik pipeline utama tersedia: ingest, duplicate, quarantine, consumer lag, freshness, batch duration, gold rows, DQ failure, dan predictions.

**Output yang diharapkan:** tujuh baris target `up`; daftar metrik dengan status `present`; baris akhir `targets up: 7/7`.

**Fallback:** jika `.venv` atau skrip tidak tersedia di N4, buka `http://100.82.255.109:9090/targets` dan tunjukkan 7 target `UP`; sampaikan metrik pipeline apa adanya dari Grafana. Jika ada metrik berstatus `absent` (misalnya `bmip_gold_rows`, `bmip_dq_failures_total`, `bmip_predictions_total` karena job gold/quality/inference belum berjalan atau Pushgateway baru restart), sebut apa adanya berapa yang `present` dan jangan mengklaim sembilan; minta Anin/Vio menjalankan batch gold, quality, dan inference sebelum rekaman.

### 7.3 — 08:00–08:20 — Grafana: Pipeline, Business, Drift (F-14, F-19 konteks)

**Aksi di layar:** buka Grafana `http://100.82.255.109:3000` → Dashboards:
1. **BMIP - Pipeline**: tunjukkan panel Freshness, Consumer lag, Batch duration, DQ failures, Gold rows, Scrape targets up.
2. **BMIP - Business**: tunjukkan Harga close, Volatilitas, Sentimen, Prediksi terbaru.
3. Sebut **BMIP - Drift**: PSI per feature, Rolling MAE 7d, Latest drift rows (boleh ditampilkan sekilas bila waktu).

**Narasi:**
> Grafana punya tiga dashboard. Pipeline menampilkan freshness, consumer lag, durasi batch, DQ failure, gold rows, dan scrape target. Business menampilkan harga, volatilitas, sentimen, dan prediksi terbaru. Drift menampilkan PSI fitur dan rolling MAE.

**Output yang diharapkan:** dashboard Grafana terisi panel/angka, bukan "No data" untuk panel utama.

**Fallback:** jika satu dashboard kosong, pindah ke dashboard lain yang terisi dan jangan mengklaim panel kosong.

### 7.4 — 08:20–08:42 — Loki: korelasi request_id (F-14)

**Aksi di layar:** buka Grafana Explore `http://100.82.255.109:3000/explore`; pilih datasource **Loki**; jalankan query:
```logql
{node="n1"} |= "demo-anin-01"
```
Time range: Last 6 hours (bila log sudah lebih lama, minta Anin kirim ulang request dengan header `X-Request-ID: demo-anin-01` sebelum take atau pakai Last 24 hours). Tunjukkan satu baris log JSON dan sorot field `request_id`, `service`, `severity`, `timestamp`.

**Narasi:**
> Untuk korelasi, saya cari request ID demo-anin-01 yang tadi dikirim Anin ke API. Loki menemukan log JSON dengan timestamp, severity, service, dan request_id yang sama. Artinya satu request bisa dilacak dari API sampai log terpusat.

**Output yang diharapkan:** minimal satu baris log JSON dengan `"request_id":"demo-anin-01"` (atau field `request_id` serupa) dan `service`/`severity`.

**Fallback:** jika tidak ketemu dengan `node="n1"`, coba `{service=~"api.*"} |= "demo-anin-01"`; jika tetap tidak ada, jelaskan bahwa log belum terkirim dan lanjut ke alert; jangan mengklaim korelasi tanpa baris.

### 7.5 — 08:42–09:10 — Alert firing → delete → resolved (F-15)

**Aksi di layar:**
1. Buka Alertmanager `http://100.82.255.109:9093`; tunjukkan alert `BmipConsumerLagHigh` aktif (dari pre-trigger).
2. Tampilkan log delivery:
   ```powershell
   Get-Content evidence\alerts\deliveries.jsonl |
     Select-String 'BmipConsumerLagHigh' |
     Select-Object -Last 4 |
     ForEach-Object { $j = $_.Line | ConvertFrom-Json; "$($j.received_at) | $($j.alert) | $($j.status) | telegram=$($j.telegram.ok) $($j.telegram.skipped)" }
   ```
3. Hapus metrik injeksi:
   ```powershell
   curl.exe -s -X DELETE "http://100.82.255.109:9091/metrics/job/demo-alert/instance/n4"
   ```
4. Sambil menunggu resolusi, lanjut ke 7.6 (security). Setelah ±30–45 detik, kembali ke Alertmanager (refresh) dan tampilkan `deliveries.jsonl` lagi; tunjukkan baris `resolved`.

**Narasi saat alert aktif:**
> Ada tujuh belas aturan alert dalam tiga grup: job failure, stream lag dan freshness, serta service dan resource. Sebelum rekaman saya menyuntikkan metrik consumer lag seribu lima ratus ke Pushgateway untuk menguji aturan BmipConsumerLagHigh. Alert aktif dan terkirim ke receiver notify, lalu tercatat di deliveries.jsonl. Sekarang saya hapus metrik injeksi; setelah evaluasi berikutnya statusnya resolved dan notifikasi selesai tercatat.

**Narasi saat resolved:**
> Ini bukti alert kembali normal: status resolved tercatat di deliveries.jsonl. Dua kelas alert lain, job failure dan service, pernah tervalidasi pada run sebelumnya; fokus demo ini pada siklus firing dan resolved BmipConsumerLagHigh.

**Output yang diharapkan:** Alertmanager menampilkan `BmipConsumerLagHigh` aktif; `deliveries.jsonl` berisi baris `firing` (atau `active`) untuk `BmipConsumerLagHigh`; setelah DELETE dan refresh, `BmipConsumerLagHigh` hilang dari Alertmanager dan deliveries berisi baris `resolved` untuk alert yang sama. Alert lain (misalnya `BmipBatchJobStale`, `BmipStreamIdle`, `BmipApiLatencyHigh`) bisa saja sedang aktif; fokus pada `BmipConsumerLagHigh` dan sebut apa adanya bila terlihat, jangan mengklaim Alertmanager kosong total.

**Fallback:** jika Alertmanager belum resolved dalam 30 detik, tunggu sekali lagi 20 detik sambil menampilkan terminal; jika masih belum, tutup dengan status `firing` yang terlihat dan jangan mengklaim resolved. Jika Telegram belum dikonfigurasi, sebut `telegram=false skipped=true` adalah mode file-only notify; webhook tetap menerima dan mencatat delivery. Cleanup wajib: pastikan DELETE sudah dijalankan sebelum selesai.

**Catatan bila ingin menampilkan rules:** buka `http://100.82.255.109:9090/alerts` atau tunjukkan `deploy\observability\rules.yml` (17 alert, 3 group) bila waktu memungkinkan.

### 7.6 — 09:10–09:35 — RBAC, secret, dan jaringan (F-16)

**Aksi di layar:**
```powershell
$base = "http://100.104.169.88:8000"
$viewerLine = Select-String -Path .env -Pattern '^BMIP_VIEWER_KEY='
$viewer = if ($viewerLine) { $viewerLine.Line.Split('=',2)[1] } else { '' }
if ($viewer -notlike 'bmip_*') {
  $keyLine = Select-String -Path .env -Pattern '^BMIP_API_KEY='
  $viewer = if ($keyLine) { $keyLine.Line.Split('=',2)[1] } else { '' }
}
curl.exe -s -o NUL -w "no-key=%{http_code}`n" "$base/v1/auth/whoami"
curl.exe -s -o NUL -w "viewer-read=%{http_code}`n" -H "X-API-Key: $viewer" "$base/v1/auth/whoami"
curl.exe -s -o NUL -w "viewer-backfill=%{http_code}`n" -X POST -H "X-API-Key: $viewer" -H "Content-Type: application/json" -d '{\"start\":\"2026-12-11T00:00:00Z\",\"end\":\"2026-12-11T02:00:00Z\"}' "$base/v1/admin/backfill"
$a = Get-Content evidence\security\tailscale-acl_20261218T091957Z.json -Raw | ConvertFrom-Json
"acl=$($a.offline_validation) allow=$($a.required_allow) deny=$($a.required_deny) live=$($a.live_test)"
git check-ignore .env
```
Lalu buka Grafana Explore `http://100.82.255.109:3000/explore`, pilih datasource **Serving** (PostgreSQL), dan jalankan query audit:
```sql
SELECT ts, actor, role, action, status, request_id
FROM ops.audit_log
ORDER BY id DESC
LIMIT 10;
```
Tunjukkan baris terbaru untuk percobaan 401/200/403 tadi; bila query tidak siap, jangan mengklaim audit tanpa bukti.

**Narasi:**
> Uji keamanan: tanpa API key, whoami mengembalikan empat ratus satu. Viewer bisa membaca dengan dua ratus, tetapi ditolak empat ratus tiga saat mencoba admin backfill. Semua percobaan itu tercatat di tabel ops.audit_log; baris terbaru terlihat di Grafana Explore. Secret disimpan di dot env yang di-ignore Git. Untuk jaringan, ACL Tailscale deny-by-default tervalidasi offline: lima belas aturan allow dan tujuh deny; uji live port-level belum dijalankan.

**Output yang diharapkan:** `no-key=401`, `viewer-read=200`, `viewer-backfill=403`, `acl=PASS allow=15 deny=7 live=status_only`, `git check-ignore .env` mencetak `.env`, dan Grafana Explore menampilkan baris `ops.audit_log` terbaru (actor, role, action, status, request_id).

**Fallback:** jika `BMIP_VIEWER_KEY` di `.env` tidak ada atau masih placeholder (bukan awalan `bmip_`), blok perintah memakai `BMIP_API_KEY`, yang oleh API dipetakan ke role `viewer` (`legacy-key`), sehingga hasil tetap `viewer-read=200` dan `viewer-backfill=403`. Jika key tetap tidak valid, tampilkan `no-key=401` dan `git check-ignore .env`; jangan menampilkan nilai key. Jika Grafana Explore atau datasource Serving tidak siap, tampilkan bukti RBAC dan ACL apa adanya dan jangan mengklaim baris audit baru tanpa layar. Catatan: di Windows PowerShell 5.1, JSON pada `curl.exe -d` harus memakai kutip ter-escape (`\"`) seperti di blok ini; tanpa escape akan muncul 422.

### 7.7 — 09:35–09:55 — Recovery, benchmark, test/CI (F-17, F-18, F-19)

**Aksi di layar:**
```powershell
$m = Get-Content evidence\faults\C3D_minio_20261218T120110Z.json -Raw | ConvertFrom-Json
"minio=$($m.status) rto=$($m.rto_seconds)s fallback=$($m.detail.fallback_checks[0].status) stale=$($m.detail.fallback_checks[0].x_data_stale) source=$($m.detail.fallback_checks[0].x_data_source)"
Select-String -Path evidence\benchmark\summary.md -Pattern "api-latest|api-range-14d|throughput-replay"
Import-Csv evidence\recovery\rto.csv | Select-Object scenario, status, rto_seconds | Format-Table -AutoSize
```
Lalu tunjukkan terminal hasil `pytest -q` yang sudah disiapkan (baris akhir `... passed`). Untuk bukti CI lengkap, buka tab GitHub Actions commit baseline atau tampilkan evidence D4 (commit `752b76e`):
```powershell
$t = Get-Content evidence\tests\d4_20261218T131746Z.json -Raw | ConvertFrom-Json
"tests=$($t.totals.tests) result=$($t.result) coverage=$($t.coverage.total_percent)% ruff=$($t.ruff.result) sqlfluff=$($t.sqlfluff.result)"
```
sebutkan commit singkat:
```powershell
git rev-parse --short HEAD
```

**Narasi:**
> Bukti recovery: saat MinIO dimatikan, API fallback ke PostgreSQL serving dan tetap dua ratus dengan X-Data-Stale true, lalu pulih dalam empat puluh satu detik. Tabel rto.csv mencatat seluruh fault injection: enam PASS dan empat partial, yaitu api-replica, circuit, disk, dan n2. Benchmark smoke: API latest p95 dua puluh enam milidetik, range empat belas hari seratus lima puluh empat milidetik, dan replay seribu request bertahan seratus request per detik tanpa error. CI menjalankan gitleaks, validasi compose, Ruff, SQLFluff, dan pytest dengan coverage minimal empat puluh persen; hasil test commit ini lulus.

**Output yang diharapkan:** `minio=PASS rto=41.16s fallback=200 stale=true source=serving`; baris benchmark api-latest p95 `26.142`, api-range-14d p95 `153.967`, throughput-replay `1000` request `100.083` per detik; tabel rto memuat 6 PASS dan 4 PARTIAL (`api-replica`, `circuit`, `disk`, `n2`); output pytest `passed` dan commit hash; jika evidence D4 ditampilkan: `tests=284 result=pass coverage=51.4% ruff=All checks passed! sqlfluff=All Finished!`.

**Fallback:** jika output pytest tidak siap, tampilkan `evidence\tests\d4_20261218T131746Z.json` sebagai bukti historis commit `752b76e` dan sebutkan commit-nya; jangan mengklaim angka coverage baru tanpa layar. Jika benchmark dibaca, sebutkan terus terang bahwa `summary.md` berstatus PARTIAL untuk baris dq-runtime, cadvisor, dan b2 (dq timeout, cadvisor fallback docker stats, b2 dataset kecil indikatif) sementara baris API dan throughput yang disebut lulus.

### 7.8 — 09:55–10:00 — Penutup

**Aksi di layar:** kembali ke terminal atau dashboard; tidak perlu membuka window baru.

**Narasi:**
> Demikian demo end-to-end BMIP: data masuk, tervalidasi, menjadi fitur dan model, disajikan lewat API dan dashboard, terpantau, aman, dan bisa pulih. Seluruh bukti tersimpan di folder evidence di repo. Terima kasih.

---

## 8. Pemetaan requirement Spek ke segmen

| Requirement | Kebutuhan ringkas | Dibuktikan oleh | Bukti di layar |
|---|---|---|---|
| F-01 | Deployment, isolasi service, health, persistence | Anin 4.1–4.2; Lois 7.7 | `docker ps` N1, health 4 node, RTO/fault MinIO |
| F-02 | Batch ingestion terjadwal dan manual, idempoten | Anin 4.3; Vio 5.2 | `make ingest-once` → `skipped_identical`; Prefect deployments/schedule/manual run |
| F-03 | Transform incremental, retry, backfill | Vio 5.2; Dhea 6.2–6.3 | Prefect `transform-silver/gold`, `backfill-gold`, run Completed; dashboard & catalog |
| F-04 | Stream producer/broker/consumer, lag | Anin 4.4; Lois 7.2–7.3 | metrik `:9101` (events/lag/freshness); Prometheus/Grafana |
| F-05 | Event-time, late event, dedup, DLQ/karantina | Anin 4.3–4.4 | ledger `skipped_identical`; fault clock `future_rejected=True`, `late_accepted=True`; metrik quarantine |
| F-06 | Medallion bronze/silver/gold | Anin 4.5; Vio 5.3; Dhea 6.3 | MinIO bucket/namespace; 12 suite GX; katalog 16 dataset |
| F-07 | Penyimpanan analitik Iceberg, snapshot/upsert | Anin 4.5; Vio 5.2 | MinIO + Lakekeeper; deployment `compact_iceberg`; overwrite partisi (narasi + evidence) |
| F-08 | Data quality sebagai gate | Vio 5.3; Dhea 6.2, 6.4 | report 12 suite/58 aturan/0 critical; fault DQ `gate_blocked=True`; dashboard Kualitas |
| F-09 | Metadata, ownership, lineage | Dhea 6.3–6.4 | katalog owner/klasifikasi/retensi/schema; lineage; governance gap 0 |
| F-10 | Serving SQL dan API read-only | Anin 4.6; Dhea 6.2 | API 200 + header, 400 invalid, 401 tanpa key; dashboard membaca API |
| F-11 | Dataset ML, eksperimen, versioning | Vio 5.4 | MLflow E1/E2, split 70/15/15 seed 42, metrik, artefak, alias champion |
| F-12 | Integrasi inference ML | Vio 5.5; Dhea 6.2 | `/v1/predict` 200 `status=ok`, malformed 422; kartu prediksi dashboard |
| F-13 | Dashboard analitik decision making | Dhea 6.2 | 4 metrik, 2 filter, freshness, kualitas, sentimen topik, konteks, prediksi |
| F-14 | Metrics, structured logs, korelasi | Lois 7.2–7.4 | 7/7 target, 9 metrik, 3 dashboard, Loki log `demo-anin-01` dengan request_id |
| F-15 | Tiga alert diuji end-to-end | Lois 7.5 | 17 rules/3 grup; `BmipConsumerLagHigh` firing→resolved via notify; riwayat `BmipBatchJobStale`, `BmipApiDown`, `BmipStreamDown` ada di runtime alerts |
| F-16 | Keamanan, auth, RBAC, audit, PII | Lois 7.6; Dhea 6.3 | 401/200/403, `ops.audit_log` di Grafana, `.env` di-ignore, ACL offline (live `status_only`); klasifikasi restricted/PII |
| F-17 | Recovery, backup, restore | Lois 7.7 | fault MinIO fallback 200 stale true, RTO 41.16 dtk; `rto.csv` (6 PASS/4 PARTIAL); target `make backup`/`make restore` ada (evidence restore T-19 tidak tersedia di origin/dev) |
| F-18 | Tests, version control, reproducibility | Lois 7.7; Anin 4.1–4.2 | pytest lulus, commit hash, CI: gitleaks/Ruff/SQLFluff/coverage ≥40% (D4 51,4%) |
| F-19 | Profiling dan trade-off | Lois 7.3, 7.7 | benchmark smoke api-latest p95 26,1 ms, range 14 hari 154,0 ms, replay 1000 request 100,08 req/s; dashboard Drift; partial dicatat |
| F-20 | Demo dan laporan | Semua segmen; Lois 7.8 | demo aktual + bukti di `evidence/`; arsitektur/kontrak ada di repo |

---

## 9. Catatan untuk pembicara (bukan untuk dibaca di depan kamera)

- **Batasan yang harus diakui bila ditanya:**
  - Data demo adalah data historis hasil backfill; badge freshness `stale` adalah perilaku yang benar.
  - Telegram belum tentu aktif; notifikasi tetap tercatat di `evidence/alerts/deliveries.jsonl`.
  - Fault injection di `rto.csv` memiliki empat status `PARTIAL` (`api-replica`, `circuit`, `disk`, `n2`); jangan mengubahnya menjadi PASS.
  - ACL Tailscale tervalidasi offline (`PASS`, 15 allow/7 deny); uji live port-level belum dijalankan (`status_only`) dan firewall belum diuji live. Jangan mengklaim uji live ACL/firewall.
  - Benchmark `summary.md` berstatus PARTIAL (baris dq-runtime, cadvisor, b2); angka yang disebut hanya baris API dan throughput yang lulus.
  - Evidence restore T-19/T-40 tidak ada di `origin/dev`; yang ditampilkan adalah fault recovery dan `rto.csv`, jadi jangan mengklaim drill restore baru di layar.
- **Jika waktu molor:** potong urutan penjelasan, jangan memotong bukti layar. Bagian yang boleh dipersingkat: Grafana Business/Drift (cukup Pipeline), tab Sentimen/Konteks (cukup salah satu setelah Ringkasan), `git check-ignore` (cukup 401/403).
- **Jika waktu kurang:** tempo bicara dinaikkan sedikit, tetapi jangan melebihi 10:00 total. Durasi tiap segmen harus tetap 2:30; potong kata, bukan bukti.
- **Jika ada langkah gagal saat rekaman:** tampilkan error apa adanya, jangan memalsukan output. Gunakan fallback yang tertulis di beat terkait. Rekaman bisa diulang per segmen.

---

## 10. Checklist rekaman per anggota

| Anggota | File klip | Sudah dicek |
|---|---|---|
| Anin | `demo_1_anin_n1.mp4` | container N1, health 4 node, `make ingest-once`, metrik `:9101`, MinIO console, API 200/400/401, header `X-Request-ID: demo-anin-01` terkirim |
| Vio | `demo_2_vio_n2.mp4` | Prefect 9 deployment + run Completed, report GX 12 suite/58 rules, MLflow E1/E2 + champion, `/v1/predict` ok + 422 |
| Dhea | `demo_3_dhea_n3.mp4` | dashboard 4 metrik + filter + Sentimen/Konteks/Kualitas, catalog `gold.mart_ml`, `bronze.social_post_raw`, lineage, governance gap 0 |
| Lois | `demo_4_lois_n4.mp4` | metrics-check 7/7, Grafana, Loki `demo-anin-01`, alert firing + DELETE + resolved, RBAC 401/200/403 + audit log Grafana, evidence ACL, recovery/benchmark/pytest + evidence D4 |
