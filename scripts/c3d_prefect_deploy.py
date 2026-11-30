#!/usr/bin/env python3
"""Register/verify the C3-C compact_iceberg deployment and write evidence.

The handoff requires the deployment to exist in the Prefect server, not just to
run locally. This script reads the live deployment, its active schedule, and the
work-pool status, then writes a timestamped JSON evidence file.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from prefect.client.orchestration import get_client

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "deploy"
OWNER = "lois"
TARGET = "compact_iceberg"
EXPECTED_CRON = "0 1 * * *"


def _commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "nogit"


def _health(api_url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{api_url.rstrip('/')}/health", timeout=5) as response:
            return response.status == 200
    except OSError:
        return False


async def _collect(pool_name: str) -> dict[str, Any]:
    async with get_client() as client:
        pool = await client.read_work_pool(pool_name)
        deployments = await client.read_deployments()
        rows = []
        for deployment in deployments:
            schedules = await client.read_deployment_schedules(deployment.id)
            rows.append(
                {
                    "name": deployment.name,
                    "id": str(deployment.id),
                    "entrypoint": deployment.entrypoint,
                    "work_pool": deployment.work_pool_name,
                    "status": str(deployment.status),
                    "paused": deployment.paused,
                    "parameters": deployment.parameters,
                    "schedules": [
                        {
                            "cron": schedule.schedule.cron,
                            "timezone": schedule.schedule.timezone,
                            "active": schedule.active,
                        }
                        for schedule in schedules
                    ],
                }
            )
        return {
            "work_pool": {
                "name": pool.name,
                "type": pool.type,
                "concurrency_limit": pool.concurrency_limit,
                "status": str(pool.status),
            },
            "deployments": sorted(rows, key=lambda row: row["name"]),
        }


def _evaluate(data: dict[str, Any], health: bool) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not health:
        errors.append("Prefect health endpoint is not 200")
    if data["work_pool"]["concurrency_limit"] != 1:
        errors.append("work pool concurrency limit is not 1")
    match = next(
        (row for row in data["deployments"] if row["name"] == TARGET), None
    )
    if match is None:
        errors.append(f"deployment {TARGET} is missing")
        return False, errors
    if match["work_pool"] != data["work_pool"]["name"]:
        errors.append(f"{TARGET} is not attached to {data['work_pool']['name']}")
    if not any(
        schedule["cron"] == EXPECTED_CRON and schedule["active"]
        for schedule in match["schedules"]
    ):
        errors.append(f"{TARGET} has no active {EXPECTED_CRON} schedule")
    return not errors, errors


def main() -> int:
    load_dotenv(ROOT / ".env")
    api_url = os.getenv("PREFECT_API_URL", "http://localhost:4200/api")
    os.environ.setdefault("PREFECT_API_URL", api_url)
    pool_name = os.getenv("PREFECT_WORK_POOL", "local-process")
    now = datetime.now(UTC)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    commit = _commit()
    health = _health(api_url)
    data = asyncio.run(_collect(pool_name))
    passed, errors = _evaluate(data, health)
    payload = {
        "id": "C3C-PREFECT-DEPLOY",
        "timestamp": now.isoformat().replace("+00:00", "Z"),
        "commit": commit,
        "owner": OWNER,
        "command": "python scripts/c3d_prefect_deploy.py",
        "result": "PASS" if passed else "FAIL",
        "api_url": api_url,
        "health": health,
        "ui_url": "http://localhost:4200/deployments",
        "target": TARGET,
        "expected_cron": EXPECTED_CRON,
        "errors": errors,
        **data,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    target = EVIDENCE / f"prefect-deploy_{stamp}_{commit}.json"
    target.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"result": payload["result"], "evidence": str(target.relative_to(ROOT))}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

