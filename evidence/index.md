# Evidence Index

Status: aktif sejak 2026-12-12.

Bukti historis sebelum commit `3e36b39` (cleanup repo) masih tersedia di Git
history. Untuk melihatnya:

```bash
git show 3e36b39^:evidence/README.md
git ls-tree -r --name-only 3e36b39^ evidence/
```

## Bukti terkurasi

| Area | File | Klaim | Cara regenerasi |
|---|---|---|---|
| deploy | `deploy/health_20261212T0450_90f42e4.md` | `dev` stack PASS (16 check) | `python scripts/doctor.py --evidence` |
| api | _(belum ada)_ | — | `make e2e-smoke` |
| backfill | _(belum ada)_ | — | `python scripts/backfill_binance.py` |
| ml | _(belum ada)_ | — | `python scripts/w2a_train.py` |
| dq | _(belum ada)_ | — | `make quality` |
| observability | _(belum ada)_ | — | `make metrics-check` |
| security | _(belum ada)_ | — | `python scripts/w2c_scan.py` |
| tests | _(belum ada)_ | — | `make test-cov` |

## Aturan pembaruan

1. Setiap PR yang mengubah perilaku harus menambah atau memperbarui satu baris
   di tabel ini.
2. Kolom "Cara regenerasi" wajib berisi perintah yang benar-benar berjalan.
3. Jangan menautkan file di `evidence/runtime/` karena tidak ikut ter-commit.
4. Hapus baris yang buktinya sudah tidak relevan; jangan biarkan tautan mati.
