# Handoff N2 - Four-Node Tailscale

| Field | Value |
| --- | --- |
| Tanggal | 2026-12-04 |
| Dari | Vio (N2) |
| Untuk | Anin (N1) |
| Branch | `feat/four-node-tailnet` |
| Node | `bmip-n2` / `100.104.204.42` |

Dokumen ini menjelaskan status N2 setelah bring-up dan tindakan yang harus
dilakukan di N1. Baca sampai bagian **Tindakan N1** sebelum menguji distribusi.

## Status N2

Semua service inti N2 healthy dan listen di alamat Tailscale:

| Container | Status | Port |
| --- | --- | --- |
| `bmip-postgres-ml-1` | healthy | `100.104.204.42:5432` |
| `bmip-mlflow-1` | healthy | `100.104.204.42:5000` |
| `bmip-api-2-1` | healthy | `100.104.204.42:8000` |
| `bmip-prefect-server-1` | healthy | `100.104.204.42:4200` |
| `bmip-cadvisor-1` | healthy | internal |
| `bmip-promtail-1` | up | internal |

Endpoint yang sudah diverifikasi `200`:

- `http://100.104.204.42:5000/health`
- `http://100.104.204.42:8000/health/ready`
- `http://100.104.204.42:4200/api/health`
- `http://100.104.204.42:5000/api/2.0/mlflow/registered-models/get?name=volatility_model`

Data yang dipulihkan dari dump N1:

- MLflow: `volatility_model` v2 dengan alias `champion` (v1 `archived`), 2
  experiment, 15 run.
- Prefect: work pool `local-process` dan 9 deployment, termasuk
  `compact_iceberg`.
- Feast: database `feast` ada; registry file tetap di repo.

## Perubahan yang ikut di-push

Perubahan berikut ada di branch ini dan **wajib ikut di N1**, bukan hanya N2:

1. `deploy/traefik/services.yaml` dan `deploy/traefik/dynamic/services.yaml`
   - health-check API timeout `3s` menjadi `10s`.
   - Alasan: `/health/ready` di N2 mengecek lake/MinIO lintas-node dan butuh
     sekitar 5,5 detik. Dengan timeout 3 detik, Traefik akan menandai `api-2`
     down dan load balancer hanya memakai `api-1`.
2. `deploy/compose.ml.yml`
   - `--allowed-hosts` MLflow menyertakan IP Tailscale N2, supaya akses lewat
     `http://100.104.204.42:5000` tidak 403.
3. `deploy/compose.base.yml`
   - healthcheck API dilonggarkan: timeout internal `15s`, timeout Docker `20s`.
4. `deploy/compose.node2.yml`
   - `postgres-ml` ditambahkan ke network `edge`. Network `data` bersifat
     `internal: true`, sehingga port publish diabaikan bila container hanya
     berada di `data`. Dengan `edge`, `100.104.204.42:5432` ter-publish.

## Tindakan N1

1. Tarik perubahan:
   ```powershell
   git fetch origin
   git switch feat/four-node-tailnet
   git pull --ff-only
   ```
2. Pastikan `.env` N1 sama dengan N2 (jangan kirim isi file ke chat/commit).
   Fingerprint SHA256 `.env` N2: `8311EE171A8A4B56C5D50F073211F88524E19A6D56F906983CE74F2F9C9E9883`.
   Jangan jalankan `make secrets` di N2/N3/N4.
3. Reload/restart Traefik N1 agar health-check timeout `10s` aktif. Pastikan
   `deploy/traefik/dynamic/services.yaml` di N1 sudah berisi `timeout: 10s`.
4. Nyalakan layanan N1 yang masih tertutup saat handoff ini dibuat:
   - Redpanda port `9092`
   - Traefik port `443`
5. Verifikasi dari N1:
   ```powershell
   Test-NetConnection 100.104.204.42 -Port 5000   # MLflow N2
   Test-NetConnection 100.104.204.42 -Port 5432   # Postgres ML N2
   Test-NetConnection 100.104.204.42 -Port 8000   # api-2 N2
   curl http://100.104.204.42:5000/health
   curl http://100.104.204.42:8000/health/ready
   curl http://100.104.204.42:4200/api/health
   ```
6. Uji load balancer dari N1: 30 request ke Traefik, harapan terbagi ke
   `api-1` dan `api-2`, tidak ada 5xx. Tanpa perubahan timeout di langkah 1-3,
   `api-2` akan dianggap down.

## Kondisi yang perlu diketahui

- PostgreSQL lokal Windows (`postgresql-x64-18`) di N2 dihentikan dan di-set
  Manual karena memakai `0.0.0.0:5432` dan memblokir Docker. Nyalakan manual
  hanya bila memang dibutuhkan.
- Saat handoff ini dibuat, dari N2 ke N1: `5432`, `9000`, `8181`, `8000`
  OPEN; `9092` dan `443` masih tertutup.
- Jangan jalankan `docker compose down -v` atau `docker volume prune` di node
  mana pun.
- Evidence uji cross-node dan load balancer belum dibuat; simpan ke
  `evidence/deploy/cross-node_<ts>.txt` dan `evidence/deploy/four-node-live_<ts>.json`.
