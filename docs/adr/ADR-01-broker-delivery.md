# ADR-01: Broker, partisi, acknowledgement, dan delivery semantics

- Status: accepted
- Date: 2026-12-22
- Scope: stream processing (`market.trades`)

## Konteks

BMIP membutuhkan jalur event pasar near-real-time dari Binance ke silver tanpa
menambah beban operasional cluster Kafka. Data stream harus dapat diputar ulang,
memiliki offset yang dapat diaudit, dan tidak menggandakan trade saat processor
restart.

## Keputusan

1. **Broker:** Redpanda (`redpandadata/redpanda:v26.2.6`) dengan API kompatibel
   Kafka, berjalan sebagai satu service di N1.
2. **Topik:** `market.trades`, 3 partisi, replication factor 1, retensi 7 hari,
   `cleanup.policy=delete`. Topik DLQ terpisah adalah `market.trades.dlq`.
3. **Producer:** library `confluent-kafka` dengan `acks=all`,
   `enable.idempotence=true`, `message.timeout.ms=15000`, dan key pesan berupa
   `trade_id`. Producer menunggu delivery report dan melempar error jika ada
   pesan yang gagal terkirim.
4. **Consumer:** consumer group `ohlcv-builder` dengan
   `enable.auto.commit=false` dan `auto.offset.reset=earliest`. Offset baru
   di-commit setelah batch berhasil ditulis ke silver (atau setelah event
   invalid masuk jalur karantina/DLQ).
5. **Delivery semantics:** at-least-once di broker/consumer. Duplikasi akibat
   reproses offset dimitigasi di sink melalui deduplikasi `(symbol, trade_id)`
   terhadap data yang sudah ada dan overwrite partisi OHLCV per `event_date`,
   sehingga hasil akhirnya idempoten.
6. **Backlog:** lag dihitung dari selisih high watermark dan committed offset
   per partisi, diekspos melalui CLI `lag` dan metrik `bmip_consumer_lag`.

## Alternatif dan trade-off

| Alternatif | Alasan tidak dipilih |
| --- | --- |
| Kafka + ZooKeeper | Butuh JVM dan proses tambahan; konsumsi memori lebih besar untuk empat laptop |
| Broker managed cloud | Bertentangan dengan batasan local-first dan sumber daya lab |
| Replication factor 3 | Tidak ada tiga broker; RF 1 diterima dengan catatan kehilangan broker berarti backlog harus diputar ulang dari sumber |

Konsekuensi utama: broker adalah single point of failure di N1 dan tidak ada
jaminan high availability. Trade-off ini disengaja dan mitigasinya ada di
ADR-05. Partisi 3 memungkinkan konsumsi paralel, tetapi urutan hanya dijamin
per partisi; karena itu window OHLCV dihitung dari `event_ts`, bukan dari urutan
kedatangan.

## Bukti implementasi

- `src/bmip/ingestion/kafka.py` — pembuatan topik, producer, key, dan ack.
- `src/bmip/transform/stream.py` — consumer group, commit setelah persist,
  `group_lag`, replay, dan deduplikasi.
- `src/bmip/transform/dlq.py` — publisher dan reader DLQ.
- `evidence/faults/C3D_processor_20261218T114405Z.json` — kill processor,
  recovery 110,88 detik, lag akhir 0, duplikat 0.
- `evidence/faults/C3D_producer_20261218T114157Z.json` — producer berhenti
  setelah publish; event tetap diproses.
