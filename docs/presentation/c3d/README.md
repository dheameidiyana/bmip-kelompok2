# Slide C3-D - Lois

Empat slide 16:9 untuk bagian Lois pada Siklus 3 (C3-D: evidence completion
dan close-out). Palet: latar putih polos `#FFFFFF`, card `#F8FAFC`, border
`#E2E8F0`, teks navy `#0F172A`, aksen pink/teal/hijau/biru/amber, font
Segoe UI.

| Slide | Isi |
| --- | --- |
| 1 | Cover + KPI: DQ 8/8, 42 test, fault 8/2, evidence 350 file, tag `c3-d-ok` + `v1.0-demo` |
| 2 | Bukti kualitas: DQ-01..08, sapuan T-01..T-42, clean clone T-25, screenshot dashboard final |
| 3 | Benchmark closeout + grafik RTO 10 skenario fault |
| 4 | Status akhir, sisa partial dengan alasan, screenshot katalog 11 dataset |

## Sumber angka

- `evidence/compliance/index.md`
- `evidence/benchmark/closeout_20261130T0715/matrix.csv`
- `evidence/benchmark/b1-compaction-probe_20261130T074543Z.json`
- `evidence/benchmark/b2-partition-probe_20261130T074543Z.json`
- `evidence/recovery/rto.csv`
- `evidence/deploy/clean-clone-final_20261129T200208Z.md`
- Screenshot: `evidence/deploy/dashboard-c3d_20261129T200006Z.png`,
  `evidence/deploy/catalog-c3d_20261129T200006Z.png`

## Regenerate

```powershell
.\.venv\Scripts\python.exe docs\presentation\c3d\build_c3d_lois_ppt.py
```

Script menulis ulang `c3-d-lois-slides.pptx` dan aset grafik di `assets/`.
