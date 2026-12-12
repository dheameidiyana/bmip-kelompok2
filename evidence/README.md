# Evidence

Folder ini menyimpan bukti yang **dikurasi** untuk klaim di README,
`docs/spec-mapping.md`, dan demo. Bukti runtime mentah tidak di-commit.

## Kebijakan

- `evidence/runtime/` diabaikan Git. Isinya health check, log, dan dump lokal.
- `evidence/alerts/*.jsonl` dan `evidence/lineage/spool/` adalah output runtime
  dan diabaikan Git.
- File bukti yang dikurasi (JSON, Markdown, CSV, PNG) di-track.
- Jangan pernah menyimpan secret, token, `.env`, private key, sertifikat, atau
  data pribadi (PII) di folder ini. Raw post URI, DID, dan handle tidak boleh
  masuk bukti.
- Setiap file bukti harus bisa diregenerasi oleh perintah yang dicatat di
  `evidence/index.md`.

## Konvensi nama

```
<area>/<nama>_<YYYYMMDDTHHMMSSZ>.<ext>
```

Contoh:

```
evidence/backfill/binance_20261212T080000Z.json
evidence/ml/train-weekly_20261214T020000Z.json
evidence/api/sentiment-topic_20261215T120000Z.json
evidence/dashboard/context_20261215T121000Z.png
```

## Area

| Folder | Isi |
|---|---|
| `api/` | smoke test endpoint dan contoh respons |
| `backfill/` | manifest backfill Binance dan Bluesky |
| `dashboard/` | screenshot dashboard |
| `dq/` | laporan Great Expectations dan dbt |
| `deploy/` | health check, clean clone, status node |
| `ml/` | training, gate, promosi, drift |
| `observability/` | metrik dan log |
| `security/` | scan dan ACL |
| `tests/` | hasil unit, contract, coverage |

Lihat `evidence/index.md` untuk daftar bukti yang sudah ada.
