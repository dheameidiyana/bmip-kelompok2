#!/usr/bin/env python3
"""Capture the live Tailscale allow/deny check for the C3-D close-out."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACL = ROOT / "deploy" / "tailscale" / "acl.json"
OUT = ROOT / "evidence" / "security"
WSL = ["wsl.exe", "-d", "Ubuntu-24.04", "-u", "root", "--"]


def run(command: list[str], timeout: int = 20) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def commit() -> str:
    return run(["git", "rev-parse", "--short", "HEAD"]).stdout.strip() or "nogit"


def status_json(command: list[str]) -> dict:
    result = run(command)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return json.loads(result.stdout)


def node_summary(payload: dict) -> dict:
    self_node = payload.get("Self") or {}
    return {
        "hostname": self_node.get("HostName"),
        "dns_name": self_node.get("DNSName"),
        "online": self_node.get("Online"),
        "tags": self_node.get("Tags"),
        "tailscale_ips": self_node.get("TailscaleIPs"),
        "key_expiry": self_node.get("KeyExpiry"),
        "tailnet": payload.get("CurrentTailnet"),
    }


def port_check(target: str, port: int, expected: str) -> dict:
    result = run([*WSL, "nc", "-vz", "-w", "6", target, str(port)], timeout=30)
    actual = "allow" if result.returncode == 0 else "deny"
    output = (result.stdout or result.stderr).strip()
    output = "\n".join(
        line for line in output.splitlines() if "Failed to translate" not in line
    )
    return {
        "port": port,
        "expected": expected,
        "actual": actual,
        "result": "PASS" if actual == expected else "FAIL",
        "returncode": result.returncode,
        "output": output,
    }


def main() -> int:
    windows = status_json(["tailscale", "status", "--json"])
    nixia = status_json([*WSL, "tailscale", "status", "--json"])
    target = (windows.get("Self") or {}).get("TailscaleIPs", [None])[0]
    if not target:
        raise RuntimeError("Windows Tailscale IPv4 address not found")

    checks = [
        port_check(target, 443, "allow"),
        port_check(target, 8000, "deny"),
        port_check(target, 5432, "deny"),
    ]
    passed = all(check["result"] == "PASS" for check in checks)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    document = {
        "id": "C3D-live-tailscale-acl",
        "timestamp": datetime.now(UTC).isoformat(),
        "commit": commit(),
        "command": "python scripts/c3d_tailscale_live.py",
        "result": "PASS" if passed else "FAIL",
        "acl_file": str(ACL.relative_to(ROOT)).replace("\\", "/"),
        "acl_sha256": hashlib.sha256(ACL.read_bytes()).hexdigest(),
        "source": "nixia (tag:bmip-user)",
        "destination": f"laptop-sccd4168-1 ({target}, tag:bmip-n1)",
        "nodes": {
            "windows": node_summary(windows),
            "nixia": node_summary(nixia),
        },
        "checks": checks,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"tailscale-status_{stamp}.json"
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    summary = {
        "result": document["result"],
        "evidence": str(path.relative_to(ROOT)),
    }
    print(json.dumps(summary, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
