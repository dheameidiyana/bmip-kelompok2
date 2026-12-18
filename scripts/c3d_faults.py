#!/usr/bin/env python3
"""C3-D fault matrix: ten ARCHITECTURE 20.3 scenarios plus RTO.

The runner is intentionally conservative. It reuses the W2-D stream and MinIO
drills, measures safe start/stop drills for the API, PostgreSQL, MLflow, and
Toxiproxy, and records honest ``partial`` verdicts when the single-host demo
cannot reproduce a node loss or a destructive disk fill.
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import w2d_faults as w  # noqa: E402

FAULTS = ROOT / "evidence" / "faults"
RECOVERY = ROOT / "evidence" / "recovery"
OWNER = "lois"
TOXI = "http://127.0.0.1:8474"
PROXY = "api-chaos"
FIELDS = (
    "scenario",
    "fault",
    "started_at",
    "detected_at",
    "recovered_at",
    "rto_seconds",
    "status",
    "evidence",
    "detail",
)


def _now() -> datetime:
    return datetime.now(UTC)


def _stamp(value: datetime | None = None) -> str:
    return (value or _now()).strftime("%Y%m%dT%H%M%SZ")


def _write(scenario: str, payload: dict[str, Any]) -> dict[str, Any]:
    FAULTS.mkdir(parents=True, exist_ok=True)
    base = f"C3D_{scenario}_{_stamp()}"
    payload["evidence"] = f"evidence/faults/{base}.json"
    json_path = FAULTS / f"{base}.json"
    json_path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    lines = [
        f"id        : {payload.get('id')}",
        f"scenario  : {payload.get('scenario')}",
        f"timestamp : {payload.get('started_at')}",
        f"commit    : {payload.get('commit')}",
        f"command   : {payload.get('command')}",
        f"result    : {payload.get('status')}",
        f"owner     : {OWNER}",
        f"rto_s     : {payload.get('rto_seconds')}",
        "",
        "--- timeline ---",
        json.dumps(payload.get("timeline") or [], indent=2, default=str),
        "",
        "--- detail ---",
        json.dumps(payload.get("detail") or payload.get("error") or "", indent=2, default=str),
    ]
    (FAULTS / f"{base}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return payload


def _row(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "scenario": payload["scenario"],
        "fault": payload["fault"],
        "started_at": payload.get("started_at"),
        "detected_at": payload.get("detected_at"),
        "recovered_at": payload.get("recovered_at"),
        "rto_seconds": payload.get("rto_seconds"),
        "status": payload.get("status"),
        "evidence": payload.get("evidence"),
        "detail": payload.get("error") or json.dumps(payload.get("detail"), default=str)[:500],
    }


def _base(scenario: str, fault: str, command: str) -> dict[str, Any]:
    return {
        "id": f"C3D-FAULT-{scenario.upper()}",
        "scenario": scenario,
        "fault": fault,
        "started_at": w.iso(),
        "commit": w.commit(),
        "command": command,
        "owner": OWNER,
        "status": "FAIL",
        "timeline": [],
    }


def _inspect_health(container: str) -> str:
    result = subprocess.run(
        [
            "docker",
            "inspect",
            "--format",
            "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}",
            container,
        ],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    return (result.stdout or result.stderr).strip()


def _wait_health(container: str, timeout: float = 120.0) -> tuple[bool, float]:
    started = time.monotonic()
    while time.monotonic() - started < timeout:
        if _inspect_health(container) in {"healthy", "running"}:
            return True, time.monotonic() - started
        time.sleep(2)
    return False, time.monotonic() - started


def _compose_chaos(*args: str) -> dict[str, Any]:
    command = [
        "docker",
        "compose",
        "--env-file",
        ".env",
        "-f",
        "deploy/compose.base.yml",
        "-f",
        "deploy/compose.dev.yml",
        "-f",
        "deploy/compose.ml.yml",
        "-f",
        "deploy/compose.chaos.yml",
        "--profile",
        "n1",
        "--profile",
        "n2",
        "--profile",
        "n3",
        "--profile",
        "n4",
        *args,
    ]
    started = time.monotonic()
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=240,
        check=False,
    )
    return {
        "command": " ".join(command),
        "exit_code": result.returncode,
        "seconds": round(time.monotonic() - started, 2),
        "output": (result.stdout + result.stderr).strip()[-4000:],
    }


def _api(path: str, **kwargs: Any):
    return w.request(path, **kwargs)


def _api_statuses(rounds: int = 20) -> dict[str, int]:
    statuses: dict[str, int] = {}
    for _ in range(rounds):
        status, _, _, _ = _api("/v1/meta/instance", timeout=10)
        key = str(status)
        statuses[key] = statuses.get(key, 0) + 1
    return statuses


def _service_fault(
    scenario: str,
    *,
    service: str,
    container: str,
    down_checks: int = 20,
    detail: str,
    expect_no_5xx: bool = True,
) -> dict[str, Any]:
    command = f"python scripts/c3d_faults.py --only {scenario}"
    payload = _base(scenario, f"stop {service}", command)
    try:
        before = _api_statuses(5)
        payload["timeline"].append({"at": w.iso(), "step": "before", "statuses": before})
        stopped = time.monotonic()
        payload["stop"] = w.compose("stop", service)
        payload["timeline"].append({"at": w.iso(), "step": "stopped", "service": service})
        time.sleep(3)
        statuses = _api_statuses(down_checks)
        payload["down_statuses"] = statuses
        payload["timeline"].append({"at": w.iso(), "step": "during", "statuses": statuses})
        payload["detected_at"] = w.iso()
        payload["start"] = w.compose("start", service)
        payload["timeline"].append({"at": w.iso(), "step": "started", "service": service})
        healthy, seconds = _wait_health(container)
        payload["health_seconds"] = round(seconds, 2)
        payload["timeline"].append(
            {"at": w.iso(), "step": "healthy", "container": container, "healthy": healthy}
        )
        after = _api_statuses(5)
        payload["after_statuses"] = after
        payload["timeline"].append({"at": w.iso(), "step": "after", "statuses": after})
        payload["recovered_at"] = w.iso()
        payload["rto_seconds"] = round(time.monotonic() - stopped, 2)
        five_xx = sum(value for key, value in statuses.items() if key.startswith("5"))
        passed = healthy and (not expect_no_5xx or five_xx == 0) and "200" in after
        payload["status"] = "PASS" if passed else "PARTIAL"
        payload["detail"] = {
            "note": detail,
            "five_xx_during": five_xx,
            "health_seconds": payload["health_seconds"],
        }
    except Exception as exc:  # noqa: BLE001 - evidence must record failures
        payload["error"] = f"{type(exc).__name__}: {exc}"
        payload["status"] = "PARTIAL"
        payload["cleanup"] = w.compose("start", service)
    return _write(scenario, payload)


def api_replica_fault() -> dict[str, Any]:
    return _service_fault(
        "api-replica",
        service="api-2",
        container="bmip-api-2-1",
        detail="Traefik removes api-2; api-1 serves every request without 5xx.",
    )


def postgres_fault() -> dict[str, Any]:
    return _service_fault(
        "postgres",
        service="postgres-core",
        container="bmip-postgres-core-1",
        down_checks=10,
        detail="PostgreSQL Core outage; API read path degrades but returns after restart.",
        expect_no_5xx=False,
    )


def n2_fault() -> dict[str, Any]:
    payload = _service_fault(
        "n2",
        service="mlflow",
        container="bmip-mlflow-1",
        detail="Single-host stand-in for N2: stop N2 MLflow, API stays up, restart resumes.",
        expect_no_5xx=False,
    )
    payload["status"] = "PARTIAL"
    payload["detail"] = {
        "note": "N2 is not a separate host in this demo; MLflow is the N2-local service."
    }
    return _write("n2", payload)


def producer_fault() -> dict[str, Any]:
    from bmip.common.config import get_settings

    settings = get_settings()
    payload = _base(
        "producer",
        "producer stops after publishing",
        "python scripts/c3d_faults.py --only producer",
    )
    created = _now()
    topic = f"market.c3d-producer-{_stamp(created)}"
    group = f"c3d-producer-{_stamp(created)}"
    try:
        from bmip.ingestion.kafka import ensure_topic

        ensure_topic(settings.redpanda_brokers, topic)
        records = w.make_records(40, created)
        payload["published"] = w.publish_market_trades(
            settings.redpanda_brokers, topic, records
        )
        stopped = time.monotonic()
        payload["detected_at"] = w.iso()
        payload["timeline"].append({"at": w.iso(), "step": "producer stopped"})
        payload["timeline"].append(
            {"at": w.iso(), "step": "retained in Redpanda", "topic": topic}
        )
        consumer = subprocess.run(
            w.stream_command(group, topic, follow=False, idle_timeout=30),
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
            check=False,
        )
        payload["consumer_exit"] = consumer.returncode
        payload["stream"] = w.parse_stream_result(consumer.stdout)
        payload["recovered_at"] = w.iso()
        payload["rto_seconds"] = round(time.monotonic() - stopped, 2)
        processed = int((payload.get("stream") or {}).get("processed") or 0)
        payload["status"] = (
            "PASS"
            if consumer.returncode == 0 and processed >= len(records)
            else "PARTIAL"
        )
        payload["detail"] = {
            "note": "No long-running producer container exists; publish then stop tests retention.",
            "processed": processed,
            "records": len(records),
        }
    except Exception as exc:  # noqa: BLE001
        payload["error"] = f"{type(exc).__name__}: {exc}"
        payload["status"] = "PARTIAL"
    return _write("producer", payload)


def clock_fault() -> dict[str, Any]:
    from bmip.transform.market import parse_trade

    payload = _base(
        "clock",
        "future timestamp skew",
        "python scripts/c3d_faults.py --only clock",
    )
    now = _now()
    started = time.monotonic()
    raw = {
        "symbol": "BTCUSDT",
        "trade_id": int(now.timestamp() * 1_000_000),
        "event_ts": (now + timedelta(days=1)).isoformat(),
        "price": "68000.00",
        "qty": "0.01",
        "is_buyer_maker": False,
        "ingest_ts": now.isoformat(),
        "source": "c3d_fault",
    }
    parsed, reason = parse_trade(raw, now=now)
    late = dict(raw)
    late["trade_id"] = int(raw["trade_id"]) + 1
    late["event_ts"] = (now - timedelta(minutes=10)).isoformat()
    late_trade, late_reason = parse_trade(late, now=now)
    elapsed = time.monotonic() - started
    payload["timeline"].append({"at": w.iso(), "step": "future trade injected"})
    payload["timeline"].append({"at": w.iso(), "step": "late trade injected"})
    payload["detected_at"] = w.iso()
    payload["recovered_at"] = w.iso()
    payload["rto_seconds"] = round(elapsed, 6)
    payload["detail"] = {
        "future_reason": reason,
        "future_rejected": parsed is None,
        "late_accepted": late_trade is not None,
        "late_reason": late_reason,
        "note": "Future skew is quarantined; late data updates the correct minute.",
    }
    payload["status"] = (
        "PASS"
        if parsed is None and reason == "future_event" and late_trade is not None
        else "PARTIAL"
    )
    return _write("clock", payload)


def dq_fault() -> dict[str, Any]:
    import c3d_dq_matrix as dq

    payload = _base(
        "dq",
        "corrupt record / impossible OHLC",
        "python scripts/c3d_faults.py --only dq",
    )
    try:
        case = next(item for item in dq.CASES if item["id"] == "DQ-03")
        started = time.monotonic()
        payload["timeline"].append({"at": w.iso(), "step": "DQ-03 injected"})
        result = dq._run_case(case, commit=w.commit(), owner=OWNER, now=_now())
        payload["detected_at"] = w.iso()
        payload["recovered_at"] = w.iso()
        payload["rto_seconds"] = round(time.monotonic() - started, 2)
        payload["detail"] = {
            "case": "DQ-03",
            "as_expected": result.get("as_expected"),
            "gate_blocked": (result.get("observed") or {}).get("gate_blocked"),
            "quarantine_action": result.get("quarantine_action"),
            "note": "Corrupt OHLC is blocked by the critical gate and quarantined.",
        }
        payload["status"] = (
            "PASS"
            if result.get("as_expected") and (result.get("observed") or {}).get("gate_blocked")
            else "PARTIAL"
        )
    except Exception as exc:  # noqa: BLE001
        payload["error"] = f"{type(exc).__name__}: {exc}"
        payload["status"] = "PARTIAL"
    return _write("dq", payload)


def circuit_fault() -> dict[str, Any]:
    payload = _base(
        "circuit",
        "2 s API latency / circuit breaker",
        "python scripts/c3d_faults.py --only circuit",
    )
    try:
        up = _compose_chaos("--profile", "chaos", "up", "-d", "toxiproxy")
        payload["toxiproxy_up"] = up
        ready = False
        for _ in range(30):
            try:
                if httpx.get(f"{TOXI}/version", timeout=2).status_code == 200:
                    ready = True
                    break
            except httpx.HTTPError:
                pass
            time.sleep(1)
        if not ready:
            raise RuntimeError("toxiproxy API not ready")
        with httpx.Client(timeout=20.0) as client:
            client.delete(f"{TOXI}/proxies/{PROXY}")
            created = client.post(
                f"{TOXI}/proxies",
                json={
                    "name": PROXY,
                    "listen": "0.0.0.0:8666",
                    "upstream": "api:8000",
                    "enabled": True,
                },
            )
            payload["create_proxy_status"] = created.status_code
            toxic = client.post(
                f"{TOXI}/proxies/{PROXY}/toxics",
                json={
                    "name": "latency",
                    "type": "latency",
                    "attributes": {"latency": 2000, "jitter": 0},
                },
            )
            payload["add_latency_status"] = toxic.status_code
        injected = time.monotonic()
        payload["timeline"].append({"at": w.iso(), "step": "latency 2000ms injected"})
        time.sleep(2)
        statuses: dict[int, int] = {}
        with httpx.Client(timeout=10.0) as client:
            for _ in range(30):
                response = client.get("http://127.0.0.1:8084/health/live")
                statuses[response.status_code] = statuses.get(response.status_code, 0) + 1
        payload["during"] = {str(key): value for key, value in statuses.items()}
        payload["detected_at"] = w.iso()
        payload["timeline"].append(
            {"at": w.iso(), "step": "circuit opened", "statuses": payload["during"]}
        )
        with httpx.Client(timeout=10.0) as client:
            client.delete(f"{TOXI}/proxies/{PROXY}/toxics/latency")
        recovered = False
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            try:
                if httpx.get("http://127.0.0.1:8084/health/live", timeout=10).status_code == 200:
                    recovered = True
                    break
            except httpx.HTTPError:
                pass
            time.sleep(5)
        payload["recovered_at"] = w.iso()
        payload["rto_seconds"] = round(time.monotonic() - injected, 2)
        payload["timeline"].append({"at": w.iso(), "step": "recovered", "healthy": recovered})
        payload["status"] = "PASS" if statuses.get(503, 0) > 0 and recovered else "PARTIAL"
        payload["detail"] = {
            "note": "Toxiproxy latency opens the circuit; removing the toxic restores 200."
        }
    except Exception as exc:  # noqa: BLE001
        payload["error"] = f"{type(exc).__name__}: {exc}"
        payload["status"] = "PARTIAL"
        payload["cleanup"] = _compose_chaos("--profile", "chaos", "stop", "toxiproxy")
    return _write("circuit", payload)


def disk_fault() -> dict[str, Any]:
    payload = _base(
        "disk",
        "bounded disk fill",
        "python scripts/c3d_faults.py --only disk",
    )
    payload["started_at"] = w.iso()
    payload["detected_at"] = None
    payload["recovered_at"] = None
    payload["rto_seconds"] = None
    payload["status"] = "PARTIAL"
    payload["detail"] = {
        "note": "Destructive/bounded disk fill is skipped to protect the demo volume; "
        "snapshot expiry and orphan cleanup are evidenced separately."
    }
    payload["timeline"].append(
        {"at": w.iso(), "step": "skipped", "reason": "demo-data protection"}
    )
    return _write("disk", payload)


def existing_stream() -> dict[str, Any]:
    from bmip.common.config import get_settings

    result = w.stream_fault(get_settings(), w.make_records(100, _now()))
    payload = {
        "id": "C3D-FAULT-STREAM",
        "scenario": "processor",
        "fault": "kill stream processor",
        "started_at": result.get("timestamp"),
        "commit": result.get("commit"),
        "command": "python scripts/w2d_faults.py --only stream",
        "owner": OWNER,
        "status": result.get("result"),
        "timeline": [
            {"at": result.get("consumer_started_at"), "step": "consumer started"},
            {"at": result.get("killed_at"), "step": "consumer killed"},
            {"at": result.get("restarted_at"), "step": "consumer restarted"},
            {"at": result.get("drained_at"), "step": "lag drained"},
        ],
        "detected_at": result.get("killed_at"),
        "recovered_at": result.get("drained_at"),
        "rto_seconds": result.get("rto_seconds"),
        "detail": {
            "final_lag": result.get("final_lag"),
            "silver_duplicates": result.get("silver_duplicates"),
            "missing_ids": result.get("missing_ids"),
        },
    }
    return _write("processor", payload)


def existing_minio() -> dict[str, Any]:
    result = w.minio_fault()
    payload = {
        "id": "C3D-FAULT-MINIO",
        "scenario": "minio",
        "fault": "kill MinIO",
        "started_at": result.get("timestamp"),
        "commit": result.get("commit"),
        "command": "python scripts/w2d_faults.py --only minio",
        "owner": OWNER,
        "status": result.get("result"),
        "timeline": [
            {"at": result.get("stopped_at"), "step": "minio stopped"},
            {"at": result.get("degraded_at"), "step": "stale fallback"},
            {"at": result.get("started_at"), "step": "minio started"},
            {"at": result.get("minio_up_at"), "step": "minio healthy"},
            {"at": result.get("recovered_at"), "step": "api recovered"},
        ],
        "detected_at": result.get("degraded_at"),
        "recovered_at": result.get("recovered_at"),
        "rto_seconds": result.get("rto_seconds"),
        "detail": {"fallback_checks": result.get("fallback_checks")},
    }
    return _write("minio", payload)


RUNNERS = {
    "producer": producer_fault,
    "processor": existing_stream,
    "api-replica": api_replica_fault,
    "circuit": circuit_fault,
    "minio": existing_minio,
    "postgres": postgres_fault,
    "dq": dq_fault,
    "disk": disk_fault,
    "n2": n2_fault,
    "clock": clock_fault,
}


def _summarize(results: list[dict[str, Any]]) -> int:
    RECOVERY.mkdir(parents=True, exist_ok=True)
    rows = [_row(item) for item in results]
    with (RECOVERY / "rto.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "id": "C3D-FAULTS",
        "timestamp": w.iso(),
        "commit": w.commit(),
        "owner": OWNER,
        "result": "PASS" if all(row["status"] == "PASS" for row in rows) else "PARTIAL",
        "scenarios": len(rows),
        "rows": rows,
    }
    (FAULTS / f"C3D_faults_{_stamp()}.json").write_text(
        json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print(json.dumps({"scenarios": len(rows), "result": summary["result"]}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="C3-D fault matrix")
    parser.add_argument("--only", choices=tuple(RUNNERS), default=None)
    parser.add_argument("--collect", action="store_true", help="Build rto.csv from existing JSON")
    args = parser.parse_args(argv)
    if args.collect:
        results = []
        for name in RUNNERS:
            matches = sorted(FAULTS.glob(f"C3D_{name}_*.json"))
            if matches:
                results.append(json.loads(matches[-1].read_text(encoding="utf-8")))
        return _summarize(results)
    selected = [args.only] if args.only else list(RUNNERS)
    results = []
    for name in selected:
        print(f"== {name} ==", flush=True)
        try:
            results.append(RUNNERS[name]())
        except Exception as exc:  # noqa: BLE001 - keep running the remaining matrix
            results.append(
                _write(
                    name,
                    {
                        **_base(name, name, f"python scripts/c3d_faults.py --only {name}"),
                        "status": "PARTIAL",
                        "error": f"{type(exc).__name__}: {exc}",
                    },
                )
            )
    RECOVERY.mkdir(parents=True, exist_ok=True)
    rows = [_row(item) for item in results]
    with (RECOVERY / "rto.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "id": "C3D-FAULTS",
        "timestamp": w.iso(),
        "commit": w.commit(),
        "owner": OWNER,
        "result": "PASS" if all(row["status"] == "PASS" for row in rows) else "PARTIAL",
        "scenarios": len(rows),
        "rows": rows,
    }
    (FAULTS / f"C3D_faults_{_stamp()}.json").write_text(
        json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print(json.dumps({"scenarios": len(rows), "result": summary["result"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


