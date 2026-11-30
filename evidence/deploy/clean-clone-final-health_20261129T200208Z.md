# Deploy health - 20261129T2001 UTC

- commit: `d7efe7a`
- env: `dev`
- result: `PASS`

| Check | Status | Detail |
|---|---|---|
| `service/traefik` | PASS | state=running health=healthy |
| `service/redpanda` | PASS | state=running health=healthy |
| `service/postgres-core` | PASS | state=running health=healthy |
| `service/minio` | PASS | state=running health=healthy |
| `service/lakekeeper` | PASS | state=running health=healthy |
| `service/api` | PASS | state=running health=healthy |
| `service/api-2` | PASS | state=running health=healthy |
| `compose/ps` | PASS | docker compose ps ok |
| `http/traefik-ping` | PASS | HTTP 200 OK |
| `http/traefik-api` | PASS | HTTP 200 {"service":"bmip-api","version":"0.2.0-w1d","commit":"local","instance":"api-2", |
| `http/minio-live` | PASS | HTTP 200  |
| `http/lakekeeper` | PASS | HTTP 200 {"health":"ok","services":{"secrets":[{"name":"read_pool","lastCheck":1795982487 |
| `http/api-ready` | PASS | HTTP 200 {"status":"ready","checks":{"lake":true,"serving":true},"instance":"api-1","deta |
| `s3/buckets` | PASS | found=['artifacts', 'backups', 'docs', 'lakehouse', 'quarantine'] missing=[] |
| `lakekeeper/namespaces` | PASS | found=['bronze', 'gold', 'quarantine', 'silver'] missing=[] |
| `postgres/ops-tables` | PASS | ops.batch_runs + ops.social_watermark |
| `postgres/lakekeeper-db` | PASS | database=lakekeeper |
