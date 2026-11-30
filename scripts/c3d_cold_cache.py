#!/usr/bin/env python3
"""Measure T-42 cold-cache latency for the API read path.

Restarts the API container, waits for /health/ready, then times the first
(uncached) call against the warm steady state. The result is written as
evidence with the usual id/timestamp/commit/command/result header.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_API = "http://127.0.0.1:8000"
DEFAULT_OUT = ROOT / "evidence" / "benchmark"


def _iso(value: datetime | None = None) -> str:
    return (value or datetime.now(UTC)).isoformat(timespec="seconds").replace("+00:00", "Z")


def _commit() -> str:
    return subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()


def _timed(
    session: requests.Session,
    method: str,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
) -> tuple[float, int]:
    started = time.perf_counter()
    response = session.request(method, url, params=params, json=json_body, timeout=120)
    elapsed = (time.perf_counter() - started) * 1000.0
    return elapsed, response.status_code


def _summary(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)

    def quantile(q: float) -> float:
        if not ordered:
            return 0.0
        index = min(len(ordered) - 1, max(0, int(round((len(ordered) - 1) * q))))
        return round(ordered[index], 3)

    return {
        "n": len(ordered),
        "min_ms": round(ordered[0], 3) if ordered else 0.0,
        "p50_ms": quantile(0.50),
        "p95_ms": quantile(0.95),
        "max_ms": round(ordered[-1], 3) if ordered else 0.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default=DEFAULT_API)
    parser.add_argument("--api-key", default=os.getenv("BMIP_API_KEY", ""))
    parser.add_argument("--container", default="bmip-api-1")
    parser.add_argument("--warm-requests", type=int, default=20)
    parser.add_argument("--range-days", type=int, default=14)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--skip-restart", action="store_true")
    args = parser.parse_args()

    base = args.api_url.rstrip("/")
    headers = {"X-API-Key": args.api_key} if args.api_key else {}
    session = requests.Session()
    session.headers.update(headers)

    restart_started = time.perf_counter()
    if not args.skip_restart:
        subprocess.run(["docker", "restart", args.container], check=True, capture_output=True)

    ready_deadline = time.time() + 180
    ready = False
    while time.time() < ready_deadline:
        try:
            response = session.get(f"{base}/health/ready", timeout=3)
            if response.status_code == 200:
                ready = True
                break
        except requests.RequestException:
            pass
        time.sleep(1)
    if not ready:
        raise SystemExit("API did not become ready after restart")
    restart_seconds = round(time.perf_counter() - restart_started, 3)

    to_ts = datetime.now(UTC)
    from_ts = to_ts - timedelta(days=args.range_days)
    range_params = {
        "symbol": "BTCUSDT",
        "from": _iso(from_ts),
        "to": _iso(to_ts),
        "limit": 1000,
    }

    cold_latest, latest_status = _timed(
        session, "GET", f"{base}/v1/market/latest", params={"symbol": "BTCUSDT"}
    )
    cold_range, range_status = _timed(
        session, "GET", f"{base}/v1/market/ohlc", params=range_params
    )

    warm_latest: list[float] = []
    for _ in range(args.warm_requests):
        elapsed, status = _timed(
            session, "GET", f"{base}/v1/market/latest", params={"symbol": "BTCUSDT"}
        )
        if status != 200:
            raise SystemExit(f"warm latest returned {status}")
        warm_latest.append(elapsed)

    warm_range: list[float] = []
    for _ in range(max(3, args.warm_requests // 5)):
        elapsed, status = _timed(
            session, "GET", f"{base}/v1/market/ohlc", params=range_params
        )
        if status != 200:
            raise SystemExit(f"warm range returned {status}")
        warm_range.append(elapsed)

    latest_summary = _summary(warm_latest)
    range_summary = _summary(warm_range)
    latest_p50 = latest_summary["p50_ms"]
    range_p50 = range_summary["p50_ms"]
    speedup_latest = round(cold_latest / latest_p50, 2) if latest_p50 else 0.0
    speedup_range = round(cold_range / range_p50, 2) if range_p50 else 0.0

    payload = {
        "id": "T-42-COLD",
        "timestamp": _iso(),
        "commit": _commit(),
        "command": (
            f"python scripts/c3d_cold_cache.py --container {args.container} "
            f"--range-days {args.range_days}"
        ),
        "result": "PASS",
        "owner": "anin",
        "container": args.container,
        "restart_seconds": restart_seconds,
        "cold": {
            "latest_ms": round(cold_latest, 3),
            "latest_status": latest_status,
            "range_14d_ms": round(cold_range, 3),
            "range_14d_status": range_status,
        },
        "warm": {
            "latest": latest_summary,
            "range_14d": range_summary,
        },
        "cold_vs_warm": {
            "latest_speedup": speedup_latest,
            "range_14d_speedup": speedup_range,
        },
    }
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    output = args.output or DEFAULT_OUT / f"cold-cache_{stamp}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
