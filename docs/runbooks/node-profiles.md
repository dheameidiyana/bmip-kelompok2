# Runbook: node profiles (C3-C)

The cluster is one compose base plus one overlay per node. Profiles select the
role; the overlay adds ports, limits, and cross-node host mappings.

## Files

| File | Role |
| --- | --- |
| `deploy/compose.base.yml` | every service, with `profiles: [n1]` … `[n4]` |
| `deploy/compose.node1.yml` | edge, ingestion, storage, query |
| `deploy/compose.node2.yml` | processing, orchestration, ML |
| `deploy/compose.node3.yml` | governance, UI, docs |
| `deploy/compose.node4.yml` | observability, security |
| `deploy/env/node1.env` … `node4.env` | non-secret addresses and ports |
| `deploy/traefik/services.yaml` | placement table and API replica list |

## Validate

```powershell
.\scripts\make.ps1 node1-config node2-config node3-config node4-config
.\scripts\make.ps1 three-node-config four-node-config
```

`c3c_nodes.py` also writes `evidence/deploy/compose-3node.yml` and
`compose-4node.yml` with `--no-interpolate`, so the evidence contains no secret
values.

## Start one node

```powershell
.\scripts\make.ps1 node1-up
.\scripts\make.ps1 node2-up
.\scripts\make.ps1 node3-up
.\scripts\make.ps1 node4-up
```

N1 includes a one-shot MinIO/Lakekeeper bootstrap. N2 loads
`deploy/compose.ml.yml` before `deploy/compose.node2.yml`; the order matters so
the node overlay can remove the local MinIO dependency from MLflow. N3 needs
the `governance` and `docs` profiles; the Make target passes them. N4 starts
Loki and Promtail through the `loki` profile.

Tailscale tags: `tag:bmip-n1` … `tag:bmip-n4`; users are `tag:bmip-user`.

## Hosts and Windows firewall

Every node maps all UI hostnames to N1 in its hosts file:

```text
100.104.169.88 api.bmip.local app.bmip.local catalog.bmip.local docs.bmip.local marquez.bmip.local grafana.bmip.local prometheus.bmip.local minio.bmip.local prefect.bmip.local mlflow.bmip.local
```

Windows Firewall allows inbound Tailscale traffic only on the published ports
(elevated PowerShell):

```powershell
New-NetFirewallRule -DisplayName "BMIP Tailscale" -Direction Inbound `
  -Protocol TCP `
  -LocalPort 80,443,3000,3002,3100,4200,5000,5002,5432,8000,8080,8082,8089,8181,8501,8502,9000,9001,9090,9091,9092,9093,9101,9187,9644 `
  -RemoteAddress 100.64.0.0/10 -Action Allow
```

If Docker Desktop uses mirrored WSL networking, add the equivalent Hyper-V
rule (ARCHITECTURE §5.5.3). The rule is scoped to the tailnet, never the LAN.

## Measured hosts

Measured on 2026-12-18 for the D2 hardening pass; the steady-state budget is in
ARCHITECTURE §5.4.

| Node | OS | RAM (GB) | Available RAM (GB) | CPU threads | Disk C: used / free (GB) | Docker images / volumes |
| --- | --- | --- | --- | --- | --- | --- |
| N3 | Windows 11 Home Single Language | 15.7 | 0.9–1.4 | 12 | 464.9 / 69.7 | 23.9 GB images, 6.9 GB volumes |
| N4 | not sampled | 15.8 | 2.4 | not sampled | 306.3 / 41.1 | not sampled |

At sample time Docker Desktop was active, so the 0.9–1.4 GB available RAM on N3
is the realistic headroom with the governance stack and Docker VM running. N4
had 2.4 GB available with Prometheus, Grafana, Loki, Alertmanager, cAdvisor,
and the exporters running.

Per-node D2 evidence: `evidence/deploy/node-hardening_n1_20261218.json`,
`node-hardening_n2_20261218.json`, `node-hardening_n3_20261218.json`, and
`node-hardening_n4_20261218.json` (hosts, firewall, containers, health). All
four nodes pass health; the seven Prometheus scrape jobs are `up`; the stream
processor listens on N1 `9101`. The N1 check initially returned HTTP 503 for
`https://grafana.bmip.local/` before the N4 firewall/healthcheck settled; the
retest returned `200` and N1 to N4:3000 TCP succeeds.

## Limits that must be said out loud

- The C3-C live check starts N1+N2 on **one laptop** with the same compose
  project. It proves the role split and the cross-node env wiring, not a real
  two-laptop network. The handoff records this.
- Four Tailscale devices exist for N1–N4 (`deploy/env/node*.env`); D2 live
  evidence covers hosts, scoped firewall, node health, and Prometheus targets
  for all four nodes (see `evidence/index.md`).
- `deploy/env/node*.env` are committed because they contain no secrets. Real
  secrets stay in the root `.env`.

### N1 is a single point of failure

N1 hosts Traefik (ingress), Redpanda (broker), MinIO, PostgreSQL Core,
Lakekeeper, the market producer, the stream processor, and API replica 1. If N1
is down the platform loses ingress, the lake, the broker, and the hot path; API
replica 2 on N2 does not compensate because Traefik and the serving store are
on N1. High availability and automatic failover are explicitly out of scope
(ARCHITECTURE §1.4), so the mitigations are manual:

- Nightly `pg_dump`/MinIO backup job on N4; restore with
  `scripts/w2d_restore.py` and the backup/restore runbooks.
- Fallback topology: `two-node` (N1 + N2 combined) or `three-node` if a laptop
  fails; see ARCHITECTURE §5.2.
- Rebuild N1 from the repository, `.env`, and the latest backup; replay and
  backfill scripts regenerate market and social data.
- No automatic failover or virtual IP exists; the demo runs from N1 by design.
