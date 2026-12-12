#!/usr/bin/env python3
"""Backfill Bluesky search results into bronze through small time windows.

The live harvester asks for everything since the last watermark. Bluesky caps
how far back ``searchPosts`` can look, so a historical backfill has to walk the
range window by window. Posts are deduplicated by URI across windows and the
silver pipeline deduplicates again by ``post_key``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, date, datetime, timedelta
from datetime import time as clock
from pathlib import Path
from typing import Any

from bmip.common.config import Settings, get_settings
from bmip.common.logging import configure_logging, get_logger
from bmip.ingestion.feeds import iter_bluesky_search
from bmip.ingestion.pipeline import run_social_batch

log = get_logger(__name__)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CACHE = ROOT / "data" / "cache" / "bluesky"
DEFAULT_STATE = ROOT / "data" / "backfill" / "bluesky_state.json"
DEFAULT_MANIFEST_DIR = ROOT / "evidence" / "backfill"
SOCIAL_MAX_AGE_DAYS = 29

TOPIC_QUERIES: dict[str, str] = {
    "btc": "bitcoin OR btc",
    "eth": "ethereum OR eth",
    "bnb": 'bnb OR "binance coin"',
    "sol": "solana OR sol",
    "xrp": "xrp OR ripple",
}


def parse_day(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM-DD, got {value!r}") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Backfill Bluesky posts into bronze")
    parser.add_argument("--start", type=parse_day, required=True)
    parser.add_argument("--end", type=parse_day, required=True)
    parser.add_argument("--window-hours", type=float, default=6.0)
    parser.add_argument(
        "--topics",
        default="market,btc,eth,bnb,sol,xrp",
        help="comma-separated: market plus any of btc,eth,bnb,sol,xrp",
    )
    parser.add_argument("--max-pages", type=int, default=10)
    parser.add_argument("--sleep", type=float, default=0.5)
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--manifest-dir", type=Path, default=DEFAULT_MANIFEST_DIR)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--no-evidence", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser


def _queries(raw: str, settings: Settings) -> dict[str, str]:
    selected = [part.strip().lower() for part in raw.split(",") if part.strip()]
    if not selected:
        raise ValueError("--topics is empty")
    unknown = [topic for topic in selected if topic != "market" and topic not in TOPIC_QUERIES]
    if unknown:
        raise ValueError(f"unknown topics: {', '.join(unknown)}")
    queries: dict[str, str] = {}
    for topic in selected:
        queries[topic] = settings.social_query if topic == "market" else TOPIC_QUERIES[topic]
    return queries


def _windows(start: date, end: date, hours: float) -> list[tuple[datetime, datetime]]:
    if hours <= 0:
        raise ValueError("window-hours must be positive")
    first = datetime.combine(start, clock(0, 0), tzinfo=UTC)
    stop = datetime.combine(end + timedelta(days=1), clock(0, 0), tzinfo=UTC)
    step = timedelta(hours=hours)
    result = []
    current = first
    while current < stop:
        nxt = min(current + step, stop)
        result.append((current, nxt))
        current = nxt
    return result


def _load_state(path: Path) -> datetime | None:
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        value = payload.get("last_completed_window")
        return datetime.fromisoformat(value) if value else None
    except (json.JSONDecodeError, OSError, ValueError):
        return None


def _save_state(path: Path, value: datetime) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"last_completed_window": value.isoformat()}), encoding="utf-8")


def run_backfill(
    settings: Settings,
    *,
    start: date,
    end: date,
    queries: dict[str, str],
    window_hours: float = 6.0,
    max_pages: int = 10,
    sleep_seconds: float = 0.5,
    cache_dir: Path | None = None,
    state_path: Path | None = None,
    resume: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    if start > end:
        raise ValueError("start must be on or before end")
    oldest = datetime.now(UTC).date() - timedelta(days=SOCIAL_MAX_AGE_DAYS)
    if start < oldest:
        raise ValueError(
            f"start is older than the contract limit ({oldest.isoformat()}); "
            "relax SOCIAL_MAX_AGE first"
        )
    windows = _windows(start, end, window_hours)
    if dry_run:
        return {
            "start": start.isoformat(),
            "end": end.isoformat(),
            "window_hours": window_hours,
            "topics": list(queries),
            "windows": len(windows),
            "requests": len(windows) * len(queries),
            "dry_run": True,
        }

    last_done = _load_state(state_path) if (resume and state_path) else None
    seen: set[str] = set()
    failures: list[dict[str, str]] = []
    accepted = 0
    rejected = 0
    skipped = 0
    requests = 0
    started = time.monotonic()

    for window_start, window_end in windows:
        if last_done is not None and window_start <= last_done:
            continue
        window_items: list[dict[str, Any]] = []
        window_uris: list[str] = []
        window_seen: set[str] = set()
        for topic, query in queries.items():
            requests += 1
            try:
                items = list(
                    iter_bluesky_search(
                        query,
                        limit=100,
                        max_pages=max_pages,
                        since=window_start,
                        until=window_end,
                        base_url=settings.bluesky_base_url,
                        cache_dir=cache_dir,
                    )
                )
            except Exception as exc:  # noqa: BLE001 - keep walking the range
                failures.append(
                    {
                        "window": window_start.isoformat(),
                        "topic": topic,
                        "error": str(exc),
                    }
                )
                log.warning(
                    "bluesky window failed",
                    extra={
                        "ctx_window": window_start.isoformat(),
                        "ctx_topic": topic,
                        "ctx_error": str(exc),
                    },
                )
                continue

            for item in items:
                uri = str(item.get("post_uri") or "")
                if not uri or uri in seen or uri in window_seen:
                    continue
                window_seen.add(uri)
                window_uris.append(uri)
                window_items.append(item)

            if sleep_seconds > 0:
                time.sleep(sleep_seconds)

        if window_items:
            try:
                result = run_social_batch(settings, window_items)
            except Exception as exc:  # noqa: BLE001 - keep walking the range
                failures.append(
                    {
                        "window": window_start.isoformat(),
                        "topic": "all",
                        "error": str(exc),
                    }
                )
            else:
                seen.update(window_uris)
                accepted += result.row_count
                rejected += result.quarantined
                if result.status == "skipped_no_posts":
                    skipped += 1

        if state_path is not None:
            _save_state(state_path, window_start)
        log.info(
            "bluesky backfill window finished",
            extra={
                "ctx_window": window_start.isoformat(),
                "ctx_seen": len(seen),
                "ctx_accepted": accepted,
            },
        )

    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "window_hours": window_hours,
        "topics": list(queries),
        "windows": len(windows),
        "requests": requests,
        "posts_seen": len(seen),
        "accepted": accepted,
        "rejected": rejected,
        "skipped_batches": skipped,
        "failures": failures,
        "duration_seconds": round(time.monotonic() - started, 2),
        "dry_run": False,
    }


def write_manifest(result: dict[str, Any], manifest_dir: Path) -> Path:
    manifest_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = manifest_dir / f"bluesky_{stamp}.json"
    target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    configure_logging()
    args = build_parser().parse_args(argv)
    settings = get_settings()

    try:
        result = run_backfill(
            settings,
            start=args.start,
            end=args.end,
            queries=_queries(args.topics, settings),
            window_hours=args.window_hours,
            max_pages=args.max_pages,
            sleep_seconds=args.sleep,
            cache_dir=args.cache_dir,
            state_path=args.state,
            resume=args.resume,
            dry_run=args.dry_run,
        )
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        print(json.dumps({"status": "failed", "error": str(exc)}), file=sys.stderr)
        return 1

    if not args.no_evidence and not result.get("dry_run"):
        result["manifest"] = str(write_manifest(result, args.manifest_dir))
    print(json.dumps(result, indent=2))
    if result.get("dry_run"):
        return 0
    return 0 if result.get("accepted", 0) > 0 or not result.get("failures") else 1


if __name__ == "__main__":
    raise SystemExit(main())
