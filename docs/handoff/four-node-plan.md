# Rencana Four-Node Tailscale - BMIP

| Field | Value |
| --- | --- |
| Status | Fase 0 selesai; Fase 1-6 belum dijalankan |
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

| Node | Peran | Device | IP aktual | Layanan |
| --- | --- | --- | --- | --- |
| N1 | edge, storage, query | `ANIN` | `100.104.169.88` | Traefik, API, Postgres core, MinIO, Lakekeeper, Redpanda |
| N2 | processing, ML | `vioouw` | `100.104.204.42` | API-2, Postgres ML, MLflow, Prefect |
| N3 | governance, UI, docs | TBD | TBD | Dashboard, catalog, Postgres gov, Marquez, docs |
| N4 | observability, security | TBD | TBD | Prometheus, Grafana, Loki, Alertmanager, exporter |

IP Tailscale tidak bisa dipilih. Nilai `100.64.0.11`-`100.64.0.14` di repo
adalah placeholder dan harus diganti dengan hasil `tailscale ip -4` setelah
keempat laptop join.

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

### 1.2 Join dan penamaan

Di setiap laptop:

```powershell
tailscale up --hostname=bmip-n1 --advertise-tags=tag:bmip-n1
```

Gunakan auth key bertag dari admin console agar tidak perlu login interaktif:

```powershell
tailscale up --auth-key=tskey-auth-... --hostname=bmip-n1 --advertise-tags=tag:bmip-n1
```

Auth key tidak boleh di-commit. Di admin console:

1. Rename device menjadi `bmip-n1`, `bmip-n2`, `bmip-n3`, `bmip-n4`.
2. Pastikan tag sesuai: `tag:bmip-n1` sampai `tag:bmip-n4`.
3. Disable key expiry untuk keempat device.
4. Aktifkan MagicDNS.

### 1.3 Catat alamat

Jalankan di setiap laptop:

```powershell
tailscale ip -4
tailscale status --json
```

Isi tabel topologi di atas. Jangan menebak alamat.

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
Test-NetConnection <N2_IP> -Port 5000
Test-NetConnection <N3_IP> -Port 8501
Test-NetConnection <N4_IP> -Port 3000
```

Dari perangkat `tag:bmip-user`:

```powershell
Test-NetConnection <N1_IP> -Port 443   # harus allow
Test-NetConnection <N1_IP> -Port 8000  # harus deny
Test-NetConnection <N1_IP> -Port 5432  # harus deny
```

Gate tambahan setelah N2 hidup: dari container N1 ke Tailscale IP N2.

```powershell
docker run --rm curlimages/curl:8.10.1 -sS --max-time 5 http://<N2_IP>:8000/health/live
```

Kalau container tidak bisa reach `100.x`, jangan lanjut. Pilih fallback secara
sadar: LAN static IP, Tailscale sidecar, atau host networking. Catat sebagai
partial kalau tidak selesai.

## Fase 2 - Samakan alamat dan konfigurasi

Target: semua file memakai IP aktual, bukan placeholder.

### 2.1 Update file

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

### 2.2 Validasi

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

### 2.3 Firewall dan hosts

Di setiap laptop, buka hanya port yang dibutuhkan dari tailnet:

```powershell
New-NetFirewallRule -DisplayName "BMIP Tailscale" `
  -Direction Inbound -Protocol TCP `
  -LocalPort 80,443,3000,3100,4200,5000,5432,8000,8082,8088,8089,8181,8501,8502,9000,9001,9090,9091,9093,9187,9644,19092 `
  -RemoteAddress 100.64.0.0/10 -Action Allow -Profile Any
```

Di setiap client dan laptop, tambahkan hosts file:

```text
<N1_IP> api.bmip.local app.bmip.local catalog.bmip.local grafana.bmip.local prometheus.bmip.local prefect.bmip.local mlflow.bmip.local marquez.bmip.local minio.bmip.local docs.bmip.local
```

Install CA `deploy/traefik/certs/bmip-ca.pem` ke Trusted Root. Jangan membuat CA
baru di N2/N3/N4.

## Fase 3 - Migrasi data ke N2/N3

Target: MLflow, Feast, Prefect, dan Marquez memakai data yang sama seperti
sebelum split.

### 3.1 Restore N2

Setelah `postgres-ml` sehat:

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

- `http://<N2_IP>:5000/api/2.0/mlflow/registered-models/get?name=volatility_model` mengembalikan champion v2.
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
| N1 | `http://<N1_IP>:8000/health/ready` | 200 |
| N2 | `http://<N2_IP>:8000/health/ready` | 200 |
| N2 | `http://<N2_IP>:4200/api/health` | 200 |
| N2 | `http://<N2_IP>:5000/health` | 200 |
| N3 | `http://<N3_IP>:8501/_stcore/health` | 200 |
| N3 | `http://<N3_IP>:8502/_stcore/health` | 200 |
| N4 | `http://<N4_IP>:9090/-/healthy` | 200 |
| N4 | `http://<N4_IP>:3000/api/health` | 200 |
| N4 | `http://<N4_IP>:3100/ready` | 200 |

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
| user | N1 | 443 | allow |
| user | N1 | 8000, 5432 | deny |

### 5.3 Dashboard dan API

- Buka `https://app.bmip.local` dari perangkat `tag:bmip-user`; harus 200.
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
6. Catat partial yang tersisa, terutama N1 sebagai SPOF dan perangkat
   `tag:bmip-user`.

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

- [ ] Empat device online, bertag, key expiry disabled.
- [ ] IP aktual mengisi seluruh `deploy/env/node*.env` dan `services.yaml`.
- [ ] `node1`-`node4` config valid.
- [ ] Container wajib di setiap node healthy.
- [ ] Matriks cross-node lulus.
- [ ] Dashboard 200 dari perangkat user.
- [ ] MLflow champion v2 dan Prefect deployment masih ada.
- [ ] Evidence 4-node tersimpan dan di-commit.
- [ ] PR reviewed dan tag `four-node-ok` dibuat.

## Keputusan yang masih terbuka

1. Apakah laptop ini (`ANIN`, `100.104.169.88`) tetap N1?
2. Apakah `vioouw` (`100.104.204.42`) masih laptop Vio dan siap N2?
3. Siapa pemilik N3 dan N4, dan apakah spesifikasinya cukup?
4. Apakah histori MLflow/Feast/Prefect/Marquez wajib dibawa?
5. Apakah ada perangkat kelima untuk `tag:bmip-user`, atau demo cukup dari
   laptop N3?
