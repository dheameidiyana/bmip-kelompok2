# Runbook: Tailscale ACL (C3-C final)

`deploy/tailscale/acl.json` is the final ACL. It is deny-by-default and
port-level least privilege: only the ports in the file are allowed.

## Tags

Tag each device in the Tailscale admin console. As of 2026-12-02, all four
nodes are tagged and have key expiry disabled:

| Tag | Device |
| --- | --- |
| `tag:bmip-n1` | edge, ingress, storage, API replica |
| `tag:bmip-n2` | processing, Prefect, MLflow, API replica |
| `tag:bmip-n3` | governance, UI, catalog, docs |
| `tag:bmip-n4` | Prometheus, Grafana, Loki, exporters |
| `tag:bmip-user` | analyst and lecturer laptops |

## Allowed matrix

| Source | Destination | Ports |
| --- | --- | --- |
| user | n1 | 443 |
| n1 | n2 | 8000, 4200, 5000, 5432 |
| n2 | n1 | 8000, 5432, 9000, 8181, 9092, 9101 |
| n1 | n3 | 5002, 8501, 8502, 3002, 8089 |
| n2 | n3 | 5002 |
| n3 | n1 | 8000 |
| n4 | n1 | 80, 443, 5432, 8000, 8080, 8082, 8181, 9000, 9001, 9101, 9644, 19092 |
| n4 | n2 | 8000, 5432, 8080 |
| n4 | n3 | 5432, 8080 |
| n1 | n4 | 3000, 3100, 9090, 9091 |
| n2/n3 | n4 | 3100, 9091 |

N1 needs `3000` and `9090` because Traefik on N1 proxies the Grafana and
Prometheus host routes to N4. Without those ports the UI routes return 502.

Everything else is denied.

## Validate offline

```powershell
.\scripts\make.ps1 c3c-acl
```

Writes `evidence/security/tailscale-acl_<ts>.json` with:

- `offline_validation: PASS` - JSON parser, known tags, required allows, and
  required denies (user cannot reach 5432/8000; N3 cannot reach storage ports);
- `live_test` - `not_run` with a reason when Tailscale is logged out, or
  `status_only` when the tailnet is up.

## Live test (opsional; bukan gate demo N1)

The tailnet is up and all four node stacks are running. The four-node demo runs
from N1, and no device carries `tag:bmip-user`, so the user-plane ACL probe is
not part of the demo gate and does not need to be run for close-out. The rule
`tag:bmip-user -> tag:bmip-n1:443` stays in `deploy/tailscale/acl.json` for any
future user device.

Port 443 on N1 is reachable from `tag:bmip-user` and, for the N4 end-to-end
demo, from `tag:bmip-n4` (along with 80 and 8082 for Traefik). Other nodes such
as N2 and N3 are intentionally denied port 443 and use N1
`8000,5432,9000,8181,9092,9101` instead. Do not treat a failed
`n2 -> n1:443` probe as a defect.

D2 close-out (2026-12-18): validasi offline PASS tercatat di
`evidence/security/tailscale-acl_20261218T091957Z.json`; hasil live tetap
`status_only` karena tidak ada perangkat `tag:bmip-user`. Probe live tetap
opsional dan tidak dijalankan untuk close-out.

If a `tag:bmip-user` device becomes available later, run from it:

```powershell
git pull --ff-only
python scripts/c3c_acl_live.py
```

The script reads `tailscale status --json`, refuses to run unless this device
has `tag:bmip-user`, requires `tag:bmip-n1:443` to connect, requires every
node/storage/ML/governance/observability port to be denied, and writes
`evidence/security/tailscale-acl-live_<ts>.json`. Exit code `0` means the
live tailnet matches `deploy/tailscale/acl.json`.

Manual equivalent:

```powershell
tailscale status
tailscale ping bmip-n1
Test-NetConnection 100.104.169.88 -Port 443   # must succeed
Test-NetConnection 100.104.169.88 -Port 8000  # must fail
Test-NetConnection 100.104.169.88 -Port 5432  # must fail
tailscale status --json > evidence/security/tailscale-status_<ts>.json
```

Record the result in the commit message. The N1 demo does not require this
probe.

For a dry run from a node that is not `tag:bmip-user`, pass
`--skip-tag-check --out <temp path>`; the result will legitimately be `FAIL`
because node tags can reach more ports than a user device.
