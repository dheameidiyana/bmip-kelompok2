#!/usr/bin/env python3
"""Capture the C3-C catalog/docs/dashboard screenshots with system Chrome."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "deploy"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
TARGETS = {
    "dashboard": "http://127.0.0.1:8501/",
    "catalog": "http://127.0.0.1:8502/",
    "docs": "http://127.0.0.1:8089/",
}


def _commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "nogit"


def main() -> int:
    now = datetime.now(UTC)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    commit = _commit()
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=CHROME,
            headless=True,
            args=["--no-sandbox", "--disable-gpu"],
        )
        page = browser.new_page(viewport={"width": 1440, "height": 1100})
        for name, url in TARGETS.items():
            response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(20000)
            target = EVIDENCE / f"{name}-c3d_{stamp}.png"
            page.screenshot(path=str(target), full_page=True)
            text = page.inner_text("body")[:500].replace("\n", " ")
            results.append(
                {
                    "name": name,
                    "url": url,
                    "status": response.status if response else None,
                    "screenshot": str(target.relative_to(ROOT)),
                    "bytes": target.stat().st_size,
                    "text_sample": text,
                }
            )
        browser.close()
    payload = {
        "id": "C3C-SCREENSHOTS",
        "timestamp": now.isoformat().replace("+00:00", "Z"),
        "commit": commit,
        "owner": "lois",
        "command": "python scripts/c3d_screenshots.py",
        "result": "PASS" if all(row["status"] == 200 for row in results) else "PARTIAL",
        "browser": CHROME,
        "screenshots": results,
    }
    target = EVIDENCE / f"screenshots-c3d_{stamp}_{commit}.json"
    target.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"result": payload["result"], "evidence": str(target.relative_to(ROOT))}))
    return 0 if payload["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

