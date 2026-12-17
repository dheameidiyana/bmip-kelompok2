#!/usr/bin/env python3
"""Generate C3 dashboard evidence from the running API and Streamlit page."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DEFAULT_API = os.getenv("BMIP_API_BASE_URL") or "http://127.0.0.1:8000"
DEFAULT_DASHBOARD = os.getenv("BMIP_DASHBOARD_URL") or "http://127.0.0.1:8501"
DEFAULT_KEY = os.getenv("BMIP_API_KEY", "")


def _stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def _get(base: str, path: str, params: dict[str, Any], key: str) -> tuple[int, Any]:
    query = urllib.parse.urlencode({name: value for name, value in params.items() if value})
    headers = {"Accept": "application/json"}
    if key:
        headers["X-API-Key"] = key
    request = urllib.request.Request(f"{base}{path}?{query}", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        return exc.code, raw[:1000]


def _launch_browser(playwright: Any) -> Any:
    try:
        return playwright.chromium.launch(channel="msedge", headless=True)
    except Exception:  # noqa: BLE001 - fall back to bundled chromium if installed
        return playwright.chromium.launch(headless=True)


def _capture(dashboard: str, output_dir: Path, stamp: str) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright

    shots: dict[str, str] = {}
    errors: list[str] = []
    try:
        with sync_playwright() as playwright:
            browser = _launch_browser(playwright)
            page = browser.new_page(viewport={"width": 1600, "height": 1200})
            page.goto(dashboard, wait_until="domcontentloaded", timeout=120000)
            page.get_by_text("Harga terakhir", exact=False).wait_for(timeout=180000)
            page.wait_for_timeout(2000)

            summary = output_dir / f"c3_ringkasan_{stamp}.png"
            page.screenshot(path=str(summary), full_page=True)
            shots["ringkasan"] = str(summary.relative_to(ROOT))

            page.set_viewport_size({"width": 1600, "height": 2000})
            page.get_by_role("tab", name="Sentimen", exact=True).click()
            page.get_by_text("Sentimen per Topik", exact=True).wait_for(timeout=120000)
            page.get_by_text("Ringkasan per simbol", exact=True).wait_for(timeout=120000)
            page.wait_for_function(
                "Array.from(document.querySelectorAll(\"[data-testid='stDataFrame']\"))"
                ".filter((el) => el.offsetParent !== null).length >= 2",
                timeout=180000,
            )
            page.get_by_text("Sentimen per Topik", exact=True).scroll_into_view_if_needed()
            page.wait_for_timeout(1500)
            sentiment = output_dir / f"c3_sentimen_{stamp}.png"
            page.screenshot(path=str(sentiment))
            shots["sentimen"] = str(sentiment.relative_to(ROOT))
            page.set_viewport_size({"width": 1600, "height": 1200})

            page.get_by_role("tab", name="Konteks", exact=True).click()
            page.get_by_text("Konteks Penyebab Pergerakan", exact=True).wait_for(timeout=120000)
            page.get_by_text("Konteks terbaru", exact=False).wait_for(timeout=180000)
            page.get_by_text("Kata kunci dominan", exact=False).wait_for(timeout=120000)
            page.get_by_text("Konteks Penyebab Pergerakan", exact=True).scroll_into_view_if_needed()
            page.wait_for_timeout(1500)
            context = output_dir / f"c3_konteks_{stamp}.png"
            page.screenshot(path=str(context), full_page=True)
            shots["konteks"] = str(context.relative_to(ROOT))
            browser.close()
    except Exception as exc:  # noqa: BLE001 - reported as failed evidence
        errors.append(f"{type(exc).__name__}: {exc}")
    return {"screenshots": shots, "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default=DEFAULT_API)
    parser.add_argument("--dashboard", default=DEFAULT_DASHBOARD)
    parser.add_argument("--api-key", default=DEFAULT_KEY)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "evidence" / "dashboards")
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    stamp = _stamp()
    endpoints = [
        ("/v1/sentiment/topics", {"symbol": "BTCUSDT"}),
        ("/v1/context/latest", {"symbol": "BTCUSDT"}),
        ("/v1/context/causes", {"symbol": "BTCUSDT", "limit": 500}),
    ]
    api_checks: list[dict[str, Any]] = []
    for path, params in endpoints:
        status, payload = _get(args.api.rstrip("/"), path, params, args.api_key)
        meta = payload.get("meta", {}) if isinstance(payload, dict) else {}
        rows = payload.get("data", []) if isinstance(payload, dict) else []
        api_checks.append(
            {
                "path": path,
                "params": params,
                "status": status,
                "count": len(rows),
                "source": meta.get("source"),
                "stale": meta.get("stale"),
                "freshness": (meta.get("freshness") or {}).get("status"),
            }
        )

    capture = _capture(args.dashboard, args.output_dir, stamp)
    api_ok = all(
        check["status"] == 200 and check["count"] > 0 for check in api_checks
    )
    screenshot_ok = not capture["errors"] and len(capture["screenshots"]) == 3
    result = {
        "id": "C3-DASHBOARD",
        "timestamp": stamp,
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "api": args.api,
        "dashboard": args.dashboard,
        "result": "pass" if api_ok and screenshot_ok else "fail",
        "api_checks": api_checks,
        "screenshots": capture["screenshots"],
        "capture_errors": capture["errors"],
        "acceptance": {
            "dashboard_loaded": "ringkasan" in capture["screenshots"],
            "api_all_200_nonempty": api_ok,
            "screenshots_present": screenshot_ok,
        },
    }
    target = args.output_dir / f"c3_{stamp}.json"
    target.write_text(
        json.dumps(result, indent=2, default=str) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(target)
    print(json.dumps(result["acceptance"], indent=2))
    if result["result"] != "pass":
        print(json.dumps(result["capture_errors"], indent=2), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
