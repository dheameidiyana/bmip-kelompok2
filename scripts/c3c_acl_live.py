#!/usr/bin/env python3
"""Run the live Tailscale ACL probe from a tag:bmip-user device.

The offline matrix in ``deploy/tailscale/acl.json`` says a user device may only
reach ``tag:bmip-n1:443``. This script proves that on the live tailnet:

* ``tailscale status --json`` must report ``tag:bmip-user`` for this device.
* N1:443 must be reachable.
* Every node, storage, ML, governance, and observability port must be denied.

Write the result to ``evidence/security/tailscale-acl-live_<ts>.json`` and exit
non-zero when the live tailnet does not match the matrix.
"""

from __future__ import annotations

import argparse
import json
import socket
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "security"

NODES = {
    "n1": "100.104.169.88",
    "n2": "100.104.204.42",
    "n3": "100.95.187.46",
    "n4": "100.82.255.109",
}

ALLOW = (("n1", 443),)

DENY = (
    ("n1", 8000),
    ("n1", 5432),
    ("n1", 9000),
    ("n1", 8181),
    ("n1", 9092),
    ("n2", 8000),
    ("n2", 5432),
    ("n2", 5000),
    ("n2", 4200),
    ("n3", 5002),
    ("n3", 8501),
    ("n3", 8502),
    ("n3", 3002),
    ("n3", 8089),
    ("n4", 3000),
    ("n4", 3100),
    ("n4", 9090),
    ("n4", 9091),
)


def _tcp(ip: str, port: int, timeout: float) -> bool:
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except OSError:
        return False


def _tailscale_status() -> dict[str, Any]:
    try:
        completed = subprocess.run(
            ["tailscale", "status", "--json"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return {}
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {}


def _self_tags(status: dict[str, Any]) -> list[str]:
    self_block = status.get("Self") or {}
    tags = self_block.get("Tags") or []
    return sorted(tag for tag in tags if isinstance(tag, str))


def _probe(name: str, port: int, timeout: float) -> dict[str, Any]:
    return {
        "node": name,
        "ip": NODES[name],
        "port": port,
        "open": _tcp(NODES[name], port, timeout),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--timeout",
        type=float,
        default=4.0,
        help="TCP connect timeout in seconds (default: 4)",
    )
    parser.add_argument(
        "--skip-tag-check",
        action="store_true",
        help="run the probes even when this device is not tag:bmip-user",
    )
    parser.add_argument(
        "--out",
        type=Path,
        help="override the evidence path",
    )
    args = parser.parse_args(argv)

    status = _tailscale_status()
    tags = _self_tags(status)
    has_user_tag = "tag:bmip-user" in tags

    if not has_user_tag and not args.skip_tag_check:
        print(
            "This device is not tagged tag:bmip-user; refusing to write a "
            "misleading live ACL result. Re-run with --skip-tag-check only for "
            "a dry run."
        )
        print(f"tags: {tags or 'unknown'}")
        return 2

    allowed = [_probe(*item, args.timeout) for item in ALLOW]
    denied = [_probe(*item, args.timeout) for item in DENY]

    allow_ok = all(item["open"] for item in allowed)
    deny_ok = all(not item["open"] for item in denied)
    result = "PASS" if allow_ok and deny_ok and (has_user_tag or args.skip_tag_check) else "FAIL"

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    payload = {
        "id": "tailscale-acl-live",
        "timestamp": stamp,
        "hostname": (status.get("Self") or {}).get("HostName"),
        "tailnet": status.get("MagicDNSSuffix"),
        "self_tags": tags,
        "bmip_user": has_user_tag,
        "skip_tag_check": bool(args.skip_tag_check),
        "allowed": allowed,
        "denied": denied,
        "result": result,
        "checks": {
            "allow_ok": allow_ok,
            "deny_ok": deny_ok,
        },
        "expected": {
            "allow": ["tag:bmip-n1:443"],
            "deny": sorted(f"tag:bmip-{node}:{port}" for node, port in DENY),
        },
    }

    out = args.out or EVIDENCE / f"tailscale-acl-live_{stamp}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({"evidence": str(out), "result": result}, indent=2))
    for item in allowed:
        print(f"allow {item['ip']}:{item['port']} open={item['open']}")
    for item in denied:
        print(f"deny  {item['ip']}:{item['port']} open={item['open']}")
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
