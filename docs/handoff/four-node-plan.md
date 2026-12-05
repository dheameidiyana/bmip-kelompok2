# Rencana Four-Node Tailscale - BMIP

| Field | Value |
| --- | --- |
| Status | Fase 0-2 selesai (firewall/hosts pending); N1-N4 stack running; cross-node + LB PASS 2026-12-05; demo dari N1; PR #6 draft, CI PASS; sisa review/merge |
| Branch | `feat/four-node-tailnet` |
| Base | `dev` (`0bf5a53`) |
| Tanggal | 2026-12-02 |
| Pemilik | Anin (N1), Vio (N2), Dhea (N3), Lois (N4) |
| Tailnet | `kelompok1kerenbgt@gmail.com` / `tail73910b.ts.net` |

Dokumen ini adalah rencana kerja, bukan klaim hasil. Fase 1-6 baru boleh
ditandai PASS setelah evidence-nya ada. N1 tetap menjadi single point of
failure untuk storage dan API; empat laptop memperbaiki pemisahan peran,
bukan membuat storage HA.

## Topologi target

| Node | Peran | Device | IP | Status | Layanan |
| --- | --- | --- | --- | --- | --- |
| N1 | edge, storage, query | `ANIN` / `bmip-n1` | `100.104.169.88` | online | Traefik, API, Postgres core, MinIO, Lakekeeper, Redpanda |
| N2 | processing, ML | `vioouw` / `bmip-n2` | `100.104.204.42` | online, direct | API-2, Postgres ML, MLflow, Prefect |
| N3 | governance, UI, docs | `DESKTOP-IKTCBU6` / `bmip-n3` | `100.95.187.46` | online, direct | Dashboard, catalog, Postgres gov, Marquez, docs |
| N4 | observability, security | `LAPTOP-SCCD4168` / `bmip-n4` | `100.82.255.109` | online, direct | Prometheus, Grafana, Loki, Alertmanager, exporter |

Keempat device sudah join, rename, dan bertag per 2026-12-02. IP di atas adalah
hasil `tailscale status`, bukan tebakan. Placeholder `100.64.0.11`-`100.64.0.14`
sudah diganti di Fase 2. Perhatikan N4 memakai `100.82.255.109`, di luar
rentang placeholder lama.

Status per 2026-12-02:

- N1, N2, N3, N4 sudah bertag dan key expiry-nya disabled.
- `tailscale ping` ke N2, N3, dan N4 berhasil. Semua lewat DERP(sin), belum ada
  jalur direct. N2 sekitar 55-60 ms; N4 sekitar 310 ms sampai 1,8 s.
- Container di N1 bisa ping N2, N3, dan N4.
- Port 5432 N2 terbuka, tetapi kredensial `prefect`/`postgres`/`bmip` dari
  `.env` repo ditolak. Port 8000, 5000, dan 4200 N2 tertutup. Artinya stack N2
  belum lengkap atau `.env` di N2 berbeda.
- N3 dan N4 belum menjalankan stack aplikasi; port 8501/8502/9090/3000 masih
  tertutup.
- ACL live test belum dijalankan. Screenshot admin baru menunjukkan
  `tagOwners`; belum ada bukti seluruh aturan ACL tersimpan.

Status per 2026-12-04:

- Dump diulang dan valid (lihat Fase 0).
- N1 stack sudah jalan: `traefik`, `postgres-core`, `minio`, `lakekeeper`,
  `redpanda`, `cadvisor`, `promtail`, dan `api` dalam keadaan `unhealthy`
  karena menunggu MLflow/Postgres ML N2.
- Port N1 yang terverifikasi terbuka: `5432`, `9000`, `9001`, `8181`, `19092`,
  `8000`, `443`.
- N2 stack belum jalan: hanya `5432` yang terbuka; `8000/5000/4200` masih
  tertutup.
- N3/N4 belum menjalankan stack.

Status per 2026-12-05:

- Keempat node online dan saling terhubung **direct**, bukan DERP.
- Keempat stack berjalan. Dari N1, seluruh port aplikasi N1/N2/N3/N4 terbuka
  dan endpoint kesehatan mengembalikan `200`.
- Load balancer API: 30 request ke `https://api.bmip.local/health/ready`
  menghasilkan 30/30 `200`, terbagi 15 `api-1` dan 15 `api-2`.
- `n1 -> n3:5432` sengaja diblokir ACL; port itu hanya diuji dari N4.
- `n2 -> n1:443` juga sengaja ditolak ACL; 443 hanya untuk `tag:bmip-user`.
  N2 memakai N1 pada `8000,5432,9000,8181,9092,9101`.
- `n2 -> n3:5002` sudah terbuka; kegagalan sebelumnya karena N3 belum siap.
- Catatan N2: `api-2` melaporkan `lake:false, serving:true`. Pembacaan lake
  lintas-node timeout sekitar 5 detik lalu fallback ke Postgres; readiness
  tetap `200` dan load balancer tidak terpengaruh. Ini optimasi, bukan blocker.
- Loki N4 menerima log dari keempat node (`node=n1,n2,n3,n4`) setelah promtail
  N1/N2/N3 di-attach ke `edge`. Prometheus N4: semua target up kecuali
  `stream-processor:9101`, yang memang belum dijalankan (`make stream`).
- Evidence: `evidence/deploy/four-node-live_20261205T065814Z.json`,
  `evidence/deploy/cross-node_20261205T065814Z.txt`,
  `evidence/security/tailscale-status-4node_20261205T065814Z.json`,
  `evidence/observability/logs-four-node_20261205T065807Z.json`
  (commit `7280740`).
- Demo dijalankan dari N1. Tidak ada perangkat `tag:bmip-user`, jadi gate ACL
  user-plane tidak dipakai untuk demo ini. Aturan `tag:bmip-user -> n1:443`
  tetap disimpan di ACL untuk pemakaian lain; skrip
  `scripts/c3c_acl_live.py` tersedia bila suatu saat perangkat itu ada.
- Sisa pekerjaan: firewall/hosts `*.bmip.local`, restore Marquez di N3 bila
  diperlukan, lalu PR ke `dev` dan tag `four-node-ok`.

## Fase 0 - Freeze dan backup (SELESAI)

Yang sudah dilakukan:

- Branch `feat/four-node-tailnet` dibuat dari `dev`.
- Docker Desktop dinyalakan; hanya `postgres-ml` dan `postgres-gov` yang
  dijalankan untuk keperluan dump.
- Backup database dibuat di `backups/` (gitignored):

| File | Ukuran | Isi |
| --- | ---: | --- |
| `backups/mlflow.dump` | 169.275 B | backend MLflow: model, run, versi |
| `backups/feast.dump` | 808 B | registry/online store Feast |
| `backups/prefect.dump` | 162.129 B | deployment dan run Prefect |
| `backups/marquez.dump` | 134.473 B | lineage Marquez |

- Dump diulang 2026-12-04 dari `bmip-postgres-ml-1` dan
  `bmip-postgres-gov-1`; ukuran sama dengan dump 2026-12-02, jadi tidak ada
  perubahan data. `pg_restore -l` valid untuk keempat file (mlflow 383,
  prefect 316, marquez 207 entri; feast kosong tanpa tabel).
- SHA256 dump 2026-12-04:
  - `mlflow` `7148C260F0E0B52F50AC8D61CC3123C99C1103D4968080B8B6F834AA75EDA849`
  - `feast` `5EE9B89E1E99160BD8CE4CFF530BD06AC7F0B4E73852154F25B3A656D0B3424B`
  - `prefect` `C7BCA821E995191A9A7A5458FC8739B344401BB7A95AF9158E08B5BFCACB4C43`
  - `marquez` `1CC41AD2DDF198C953D77152D495F8A843A041AE121525FB0A8E3588221D256A`
- Database `feast` memang kosong (0 tabel) karena tabel online store Feast
  dibuat saat materialize; ini bukan dump gagal.

- `scripts/c3c_nodes.py` static PASS untuk node1-node4, 3-node, dan 4-node.
- `scripts/c3c_acl.py` offline PASS.
- Gap sebelum start sudah diperbaiki (lihat bagian berikut).

Jangan menjalankan `docker compose down -v` atau `make reset` pada N1. Volume
`postgres-core`, MinIO, dan Lakekeeper adalah data utama.

## Gap yang sudah diperbaiki

| Gap | Perbaikan | File |
| --- | --- | --- |
| Traefik N1 tidak diizinkan ke Grafana/Prometheus N4 | ACL N1 -> N4 membuka `3000,3100,9090,9091` | `deploy/tailscale/acl.json`, `docs/runbooks/tailscale-acl.md` |
| API N1 tidak bisa resolve MLflow/Postgres ML N2 | `api.extra_hosts` dan env ML/Feast ditambahkan ke overlay N1 | `deploy/compose.node1.yml` |
| MLflow N2 menunggu MinIO lokal | `depends_on` di-override ke `postgres-ml` + `mlflow-db-init`; `minio` dipetakan ke N1 | `deploy/compose.node2.yml` |
| MLflow terekspos ke semua interface | Port bind ke `${BMIP_BIND_ADDRESS}:${BMIP_MLFLOW_PORT}` | `deploy/compose.ml.yml` |
| MLflow menolak Host `mlflow.bmip.local` | `--allowed-hosts` diperluas | `deploy/compose.ml.yml` |
| `node2-up` tidak memuat overlay ML | `COMPOSE_NODE2` memuat `compose.ml.yml` sebelum `compose.node2.yml` | `Makefile` |
| Prometheus hanya scrape satu replica | Job `api-2` ditambahkan; label `replica` ditambahkan | `deploy/observability/prometheus.yml` |
| Stream target menunjuk host N4 | Target `stream-processor:9101`; dev memakai `host-gateway`, N4 memakai IP N1 | `deploy/observability/prometheus.yml`, `deploy/compose.dev.yml`, `deploy/compose.node4.yml` |
| Validasi node2 tidak memuat ML | `c3c_nodes.py` memuat `compose.ml.yml` untuk node2 dan config gabungan | `scripts/c3c_nodes.py` |
| Port host tidak ter-publish untuk service di network `data` (`internal: true`) | Service yang punya `ports` juga di-attach ke `edge`: N1 `postgres-core`/`minio`/`lakekeeper`/`redpanda`, N2 `postgres-ml`, N3 `postgres-gov`, N4 `prometheus`/`alertmanager`/`pushgateway`/`postgres-exporter` | `deploy/compose.node1.yml`, `deploy/compose.node2.yml`, `deploy/compose.node3.yml`, `deploy/compose.node4.yml` |
| `/health/ready` lintas-node memicu circuit breaker | Router `api-health-host` (priority 35) melewati `api-circuit`; health probe tetap kena `api-headers` saja | `deploy/traefik/dynamic/api.yml` |
| N2 diminta mengakses Redpanda `9092` | Listener internal `9092` ikut di-publish di N1; `19092` tetap untuk klien eksternal | `deploy/compose.node1.yml` |
| Promtail tidak bisa push log ke Loki N4 | `promtail` di N1/N2/N3 juga di-attach ke `edge`; network `data` bersifat internal dan tidak punya route ke tailnet | `deploy/compose.node1.yml`, `deploy/compose.node2.yml`, `deploy/compose.node3.yml` |

Urutan overlay N2 penting:

```text
compose.base.yml -> compose.ml.yml -> compose.node2.yml
```

`compose.node2.yml` harus dimuat setelah `compose.ml.yml` agar override
`mlflow.depends_on` dan `extra_hosts` menang.

## Fase 1 - Onboarding tailnet

Target: empat device online, bertag, dan saling ping.

### 1.1 Inventaris

Catat untuk setiap laptop:

- OS dan versi Windows.
- RAM dan ruang disk kosong.
- Docker Desktop dan WSL2 aktif.
- Tailscale terpasang dan versi.
- Port yang sudah dipakai project lain.

Minimal 16 GB RAM per laptop. N1 disarankan 32 GB.

### 1.2 Join dan penamaan (SELESAI)

Keempat device sudah join dan memakai nama yang benar:

| Node | Hostname | IP |
| --- | --- | --- |
| N1 | `bmip-n1` | `100.104.169.88` |
| N2 | `bmip-n2` | `100.104.204.42` |
| N3 | `bmip-n3` | `100.95.187.46` |
| N4 | `bmip-n4` | `100.82.255.109` |

Status: keempat device sudah bertag dan key expiry-nya disabled. Yang masih
harus dipastikan hanya ACL benar-benar tersimpan, bukan sekadar `tagOwners`
yang terlihat di editor.

Tag tidak bisa hanya di-rename. Pasang lewat admin console atau ulangi
`tailscale up` dengan auth key bertag:

```powershell
tailscale up --auth-key=tskey-auth-... --hostname=bmip-n1 --advertise-tags=tag:bmip-n1
```

Auth key tidak boleh di-commit.

### 1.3 Catat alamat (SELESAI)

Alamat sudah dicatat di tabel topologi. Untuk audit ulang kapan saja:

```powershell
tailscale ip -4
tailscale status --json
```

Jangan menebak alamat; ambil dari output `tailscale status`.

### 1.4 Terapkan ACL

Tempel `deploy/tailscale/acl.json` ke Tailscale admin console. ACL hanya
berlaku pada device bertag; device tanpa tag akan ditolak.

Validasi offline:

```powershell
.\.venv\Scripts\python.exe scripts\c3c_acl.py
```

### 1.5 Gate Fase 1

Dari N1:

```powershell
tailscale ping bmip-n2
tailscale ping bmip-n3
tailscale ping bmip-n4
Test-NetConnection 100.104.204.42 -Port 5000
Test-NetConnection 100.95.187.46 -Port 8501
Test-NetConnection 100.82.255.109 -Port 3000
```

Catatan 2026-12-02: `tailscale ping` ke N2, N3, dan N4 berhasil, dan container
di N1 juga bisa ping ketiganya. Semua jalur masih lewat DERP(sin), belum
direct. N2 sekitar 55-60 ms; N4 sekitar 310 ms sampai 1,8 s. Masih cukup untuk
scrape Prometheus 15 detik, tetapi jangan menaruh koneksi Postgres lintas
N1-N4 di jalur itu.

Port aplikasi belum bisa dipakai sebagai gate karena stack belum lengkap:
N2 `8000/5000/4200` tertutup (hanya `5432` terbuka), N3 `8501/8502` dan N4
`9090/3000` tertutup.

Demo memakai N1, jadi tidak ada uji ACL dari perangkat `tag:bmip-user`.
Traefik cukup diuji dari N1:

```powershell
Test-NetConnection 100.104.169.88 -Port 443   # harus allow
curl.exe -k -H "Host: api.bmip.local" https://100.104.169.88/health/ready
```

Gate tambahan setelah N2 hidup: dari container N1 ke Tailscale IP N2.

```powershell
docker run --rm curlimages/curl:8.10.1 -sS --max-time 5 http://100.104.204.42:8000/health/live
```

Kalau container tidak bisa reach `100.x`, jangan lanjut. Pilih fallback secara
sadar: LAN static IP, Tailscale sidecar, atau host networking. Catat sebagai
partial kalau tidak selesai.

### 1.6 MagicDNS vs IP (keputusan)

MagicDNS aktif dan sudah diuji pada 2026-12-02:

- `Resolve-DnsName bmip-n2` di host mengembalikan `100.104.204.42`.
- `nslookup bmip-n2` di dalam container Alpine juga resolve, karena Docker
  Desktop meneruskan DNS ke MagicDNS host.
- Container di N1 bisa ping `100.82.255.109` (N4), jadi routing tailnet dari
  container berjalan.

Meski begitu, nama tidak bisa menggantikan IP di semua tempat:

| Pemakaian | Nama bisa? | Alasan |
| --- | --- | --- |
| `BMIP_BIND_ADDRESS` / `BMIP_EDGE_BIND_ADDRESS` | Tidak | `ports:` Docker hanya menerima IP literal (`invalid IP address`) |
| `extra_hosts: "mlflow:${BMIP_N2_HOST}"` | Tidak | `/etc/hosts` butuh IP; Docker menolak `--add-host mlflow:bmip-n2` |
| Hosts file `*.bmip.local` | Tidak | Baris hosts harus `IP nama` |
| Firewall `-RemoteAddress` | Tidak | Butuh IP/CIDR |
| ACL | Tidak | ACL memakai tag, bukan nama device |
| Akses manusia (`ssh`, browser, `tailscale ping`) | Ya | MagicDNS resolve di host |
| Env berisi URL penuh (`MLFLOW_TRACKING_URI`) | Ya, dengan syarat | Container harus bisa resolve; sudah terbukti di N1, belum diuji di N2-N4 |

Keputusan: **hybrid**.

- Compose, Traefik, ACL, dan firewall tetap memakai IP.
- MagicDNS dipakai untuk akses manusia, dokumentasi, dan troubleshooting.
- Jangan mengganti alias seperti `mlflow`, `dashboard`, atau `api-2` menjadi
  FQDN tanpa refactor `extra_hosts` dan `--allowed-hosts` MLflow.

IP Tailscale stabil selama device tidak dihapus dari tailnet; rename tidak
mengubah IP. Jadi risiko IP berubah jauh lebih kecil daripada biaya refactor
nama di seluruh config.

## Fase 2 - Samakan alamat dan konfigurasi

Target: semua file memakai IP aktual, bukan placeholder.

### 2.1 Update file (SELESAI)

Nilai aktual yang harus dipasang:

| Node | `BMIP_BIND_ADDRESS` / `BMIP_EDGE_BIND_ADDRESS` |
| --- | --- |
| N1 | `100.104.169.88` |
| N2 | `100.104.204.42` |
| N3 | `100.95.187.46` |
| N4 | `100.82.255.109` |

`BMIP_N1_HOST`-`BMIP_N4_HOST` di keempat file memakai urutan yang sama:
`100.104.169.88`, `100.104.204.42`, `100.95.187.46`, `100.82.255.109`.

| File | Yang diubah |
| --- | --- |
| `deploy/env/node1.env` | `BMIP_BIND_ADDRESS`, `BMIP_EDGE_BIND_ADDRESS`, `BMIP_N1_HOST`-`BMIP_N4_HOST` |
| `deploy/env/node2.env` | Sama |
| `deploy/env/node3.env` | Sama |
| `deploy/env/node4.env` | Sama |
| `deploy/traefik/services.yaml` | `nodes.n1.address`-`nodes.n4.address` |
| `docs/runbooks/tailscale-acl.md` | Contoh `Test-NetConnection` memakai IP aktual |

Jangan mengubah `.env` rahasia menjadi nilai berbeda per node. Satu `.env`
yang sama harus dipakai di keempat laptop. Jangan jalankan `make secrets` di
N2/N3/N4.

Opsional: buat `scripts/tailnet-env.ps1` yang membaca `tailscale status --json`
dan menghasilkan `deploy/env/tailnet.generated.env` (gitignored), lalu dimuat
setelah node env. Ini menghilangkan copy IP manual dan mencegah placeholder
lolos. Skrip ini belum dibuat; kerjakan hanya kalau update manual mulai
menimbulkan kesalahan.

### 2.2 Validasi (PASS)

```powershell
docker compose --env-file .env --env-file deploy/env/node1.env `
  -f deploy/compose.base.yml -f deploy/compose.node1.yml `
  --profile n1 --profile promtail config --quiet

docker compose --env-file .env --env-file deploy/env/node2.env `
  -f deploy/compose.base.yml -f deploy/compose.ml.yml -f deploy/compose.node2.yml `
  --profile n2 --profile promtail config --quiet

docker compose --env-file .env --env-file deploy/env/node3.env `
  -f deploy/compose.base.yml -f deploy/compose.node3.yml `
  --profile n3 --profile governance --profile docs --profile promtail config --quiet

docker compose --env-file .env --env-file deploy/env/node4.env `
  -f deploy/compose.base.yml -f deploy/compose.node4.yml `
  --profile n4 --profile loki --profile promtail config --quiet
```

Lalu:

```powershell
.\.venv\Scripts\python.exe scripts\c3c_nodes.py
```

Hasil 2026-12-02: config node1-node4 exit 0; `c3c_nodes.py` PASS;
`c3c_acl.py` PASS (offline, live test `status_only`). Docker juga berhasil
bind ke `100.104.169.88:18080` (container uji sementara, sudah dihapus).

### 2.3 Firewall dan hosts (SEBAGIAN)

Belum dijalankan karena shell saat ini tidak elevated. Hosts file sudah berisi
entry MagicDNS yang dikelola Tailscale, tetapi entry `*.bmip.local` belum
ditambahkan.

Di setiap laptop, buka hanya port yang dibutuhkan dari tailnet:

```powershell
New-NetFirewallRule -DisplayName "BMIP Tailscale" `
  -Direction Inbound -Protocol TCP `
  -LocalPort 80,443,3000,3100,4200,5000,5432,8000,8082,8088,8089,8181,8501,8502,9000,9001,9090,9091,9093,9187,9644,19092 `
  -RemoteAddress 100.64.0.0/10 -Action Allow -Profile Any
```

Di setiap client dan laptop, tambahkan hosts file:

```text
100.104.169.88 api.bmip.local app.bmip.local catalog.bmip.local grafana.bmip.local prometheus.bmip.local prefect.bmip.local mlflow.bmip.local marquez.bmip.local minio.bmip.local docs.bmip.local
```

Install CA `deploy/traefik/certs/bmip-ca.pem` ke Trusted Root. Jangan membuat CA
baru di N2/N3/N4.

## Fase 3 - Migrasi data ke N2/N3

Target: MLflow, Feast, Prefect, dan Marquez memakai data yang sama seperti
sebelum split.

### 3.1 Restore N2

Prasyarat 2026-12-02: port 5432 N2 terbuka, tetapi kredensial `prefect`,
`postgres`, `bmip`, dan `marquez` dari `.env` repo semuanya ditolak. Samakan
`.env` di N2 dengan `.env` repo (jangan jalankan `make secrets` di N2), lalu
pastikan koneksi ini berhasil sebelum restore:

```powershell
docker run --rm -e PGPASSWORD=<PREFECT_DB_PASSWORD> postgres:16.15-alpine `
  psql -h 100.104.204.42 -U prefect -d postgres -tAc "select 1"
```

Setelah `postgres-ml` sehat dan kredensial cocok:

```powershell
docker cp backups/mlflow.dump bmip-postgres-ml-1:/tmp/mlflow.dump
docker exec bmip-postgres-ml-1 pg_restore -U prefect -d mlflow --clean --if-exists /tmp/mlflow.dump

docker cp backups/feast.dump bmip-postgres-ml-1:/tmp/feast.dump
docker exec bmip-postgres-ml-1 pg_restore -U prefect -d feast --clean --if-exists /tmp/feast.dump

docker cp backups/prefect.dump bmip-postgres-ml-1:/tmp/prefect.dump
docker exec bmip-postgres-ml-1 pg_restore -U prefect -d prefect --clean --if-exists /tmp/prefect.dump
```

### 3.2 Restore N3

Setelah `postgres-gov` sehat:

```powershell
docker cp backups/marquez.dump bmip-postgres-gov-1:/tmp/marquez.dump
docker exec bmip-postgres-gov-1 pg_restore -U marquez -d marquez --clean --if-exists /tmp/marquez.dump
```

### 3.3 Verifikasi

- `http://100.104.204.42:5000/api/2.0/mlflow/registered-models/get?name=volatility_model` mengembalikan champion v2.
- Prefect `compact_iceberg` masih terdaftar.
- Marquez menampilkan lineage lama, bukan kosong.
- Kalau restore gagal, fallback-nya latih ulang champion dan daftarkan ulang
  Prefect. Catat sebagai pekerjaan tambahan.

MinIO tetap di N1; artefak model tidak perlu disalin.

## Fase 4 - Build dan start

Target: setiap node menjalankan perannya tanpa container yang salah tempat.

### 4.1 Build image per node

| Node | Image yang dibangun |
| --- | --- |
| N1 | `api` |
| N2 | `api`, `mlflow` |
| N3 | `dashboard`, `catalog` |
| N4 | tidak ada image aplikasi |

Gunakan commit yang sama di keempat laptop.

### 4.2 Urutan start

Wajib N1 -> N2 -> N3 -> N4.

Catatan: API N1 bisa sementara `unhealthy` setelah N1 start karena MLflow dan
Postgres ML belum ada di N2. Jangan panik dan jangan mengubah config; nyalakan
N2, lalu cek ulang `/health/ready` di N1. Urutan ini tidak bisa dibalik karena
N2 membutuhkan MinIO/Postgres core N1.

N1:

```powershell
.\scripts\make.ps1 node1-up
```

Prasyarat N1 (2026-12-04): port `5432` sempat dipakai service Windows
`postgresql-x64-18`. Service itu harus di-stop dan startup-nya diubah ke
Manual dari PowerShell Administrator sebelum `node1-up`:

```powershell
Stop-Service postgresql-x64-18 -Force
Set-Service postgresql-x64-18 -StartupType Manual
```

Kalau service itu dibiarkan jalan, `postgres-core` gagal bind
`100.104.169.88:5432`. Kalau container sempat dibuat saat bind gagal,
`docker compose up -d --force-recreate <service>` untuk menerapkan ulang port.

N2:

```powershell
.\scripts\make.ps1 node2-up
```

N3:

```powershell
.\scripts\make.ps1 node3-up
```

N4:

```powershell
.\scripts\make.ps1 node4-up
```

Jika `make` tidak ada, gunakan perintah `docker compose` ekuivalen dari
`docs/install.md`.

### 4.3 Cek awal

```powershell
docker ps --format "table {{.Names}}\t{{.Status}}"
```

Jangan lanjut ke Fase 5 kalau masih ada container `unhealthy` yang menjadi
dependency langsung.

## Fase 5 - Validasi dan evidence

Target: klaim 4-node punya bukti, bukan hanya `docker compose config`.

### 5.1 Health per node

| Node | URL | Harapan |
| --- | --- | --- |
| N1 | `http://100.104.169.88:8000/health/ready` | 200 |
| N2 | `http://100.104.204.42:8000/health/ready` | 200 |
| N2 | `http://100.104.204.42:4200/api/health` | 200 |
| N2 | `http://100.104.204.42:5000/health` | 200 |
| N3 | `http://100.95.187.46:8501/_stcore/health` | 200 |
| N3 | `http://100.95.187.46:8502/_stcore/health` | 200 |
| N4 | `http://100.82.255.109:9090/-/healthy` | 200 |
| N4 | `http://100.82.255.109:3000/api/health` | 200 |
| N4 | `http://100.82.255.109:3100/ready` | 200 |

### 5.2 Matriks cross-node

| Dari | Ke | Port | Harapan |
| --- | --- | --- | --- |
| N1 | N2 | 5000, 5432 | allow |
| N1 | N3 | 8501, 8502, 8089 | allow |
| N1 | N4 | 3000, 9090 | allow |
| N2 | N1 | 5432, 9000, 8181, 9092 | allow |
| N3 | N1 | 8000 | allow |
| N4 | N1 | 8000, 5432, 9090 | allow |
| N4 | N2 | 8000, 5432 | allow |
| N1 (lokal) | N1 | 443 | allow |

Tidak ada perangkat `tag:bmip-user` untuk demo, jadi baris `user` dihapus dari
gate. Aturan `tag:bmip-user -> n1:443` tetap ada di ACL untuk pemakaian lain.

### 5.3 Dashboard dan API

- Buka `https://app.bmip.local` dari N1 (hosts entry ke `100.104.169.88`); harus 200.
- Cek champion di dashboard: `volatility_model` v2.
- Uji load balancer dari N1: 30 request ke Traefik, harapan terbagi ke
  `api-1` dan `api-2`; tidak ada 5xx.
- Uji `https://grafana.bmip.local` dan `https://prometheus.bmip.local`.

### 5.4 Evidence yang harus dibuat

- `evidence/security/tailscale-status-4node_<ts>.json`
- `evidence/deploy/four-node-live_<ts>.json`
- `evidence/deploy/cross-node_<ts>.txt`
- `evidence/deploy/compose-4node_<ts>.yml`
- `docs/handoff/four-node.md`
- Update `docs/handoff/c3-d.md`: partial "N2 disimulasikan" baru ditutup kalau
  benar-benar dua laptop.
- Update `README.md` dan `docs/spec-mapping.md` hanya setelah evidence ada.

Jangan memakai evidence single-laptop C3-D untuk klaim 4-node.

## Fase 6 - Close-out

1. Commit konfigurasi non-secret dan evidence.
2. PR ke `dev`, minta review Dhea/Vio/Lois.
3. Tunggu CI hijau.
4. Buat tag baru `four-node-ok` setelah validasi PASS.
5. Jangan memindahkan `v1.0-demo`, `c3-d-ok`, atau tag lama.
6. Catat partial yang tersisa, terutama N1 sebagai SPOF. Demo dijalankan dari
   N1 (`tag:bmip-user` tidak dipakai).

## Rollback

Kalau cross-node gagal:

1. Hentikan node N2/N3/N4 tanpa `-v`.
2. Kembalikan `.env` ke `BMIP_BIND_ADDRESS=127.0.0.1` dan
   `BMIP_EDGE_BIND_ADDRESS=0.0.0.0`.
3. Jalankan stack satu laptop:
   ```powershell
   docker compose --env-file .env `
     -f deploy/compose.base.yml -f deploy/compose.dev.yml -f deploy/compose.ml.yml `
     --profile n1 --profile n2 --profile n3 up -d
   ```
4. Data N1 tetap aman karena volume tidak dihapus.

## Definisi selesai

- [x] Empat device join dan rename menjadi `bmip-n1`-`bmip-n4`.
- [x] Empat device online, bertag, key expiry disabled.
- [x] IP aktual mengisi seluruh `deploy/env/node*.env` dan `services.yaml`.
- [x] `node1`-`node4` config valid.
- [x] `c3c_nodes.py` PASS dan `c3c_acl.py` offline PASS (2026-12-02).
- [x] Container wajib di setiap node healthy.
- [x] Matriks cross-node lulus (evidence `20261205T065814Z`).
- [x] Dashboard 200 dari N1: `app`, `grafana`, `mlflow`, dan `docs` `200`;
  `prometheus`/`marquez` `401` karena basic auth, artinya route hidup.
- [x] MLflow champion `volatility_model` v2 dan 9 deployment Prefect ada
  setelah restore dump.
- [x] Evidence 4-node tersimpan dan di-commit (`20261205T065814Z`).
- [x] PR draft #6 dibuat, CI `gate` PASS.
- [ ] Review Dhea/Vio/Lois lalu merge ke `dev`.
- [x] Tag `four-node-ok` dibuat pada commit final branch ini.

## Keputusan yang sudah ditutup

1. Kredensial Postgres N2: `.env` N2 identik dengan N1
   (`8311EE...9883`); masalah lama karena `.env` berbeda.
2. Stack N2: lengkap dan healthy (`5432/5000/8000/4200`).
3. Histori MLflow/Prefect/Feast: dipulihkan dari dump N1.
4. Demo: dari N1, tanpa perangkat `tag:bmip-user`.
5. Tag `four-node-ok`: dibuat setelah evidence PASS dan CI hijau.

## Yang masih perlu dipantau

1. RAM/disk N3 (`DESKTOP-IKTCBU6`) dan N4 (`LAPTOP-SCCD4168`) belum diukur
   formal. Minimal 16 GB per laptop; N1 disarankan 32 GB.
2. `api-2` masih `lake:false` saat lake lintas-node timeout; fallback ke
   Postgres. Ini optimasi, bukan blocker demo.
3. `stream-processor:9101` down sampai `make stream` dijalankan.
