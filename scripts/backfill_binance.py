#!/usr/bin/env python3
"""Backfill Binance Vision 1-minute klines into silver.market_ohlcv_1m.

The streaming processor only fills silver while the live feed is running. This
script rebuilds the same table for a historical range from Binance Vision, so
gold and serving can be refreshed after a gap. The write is idempotent: rows
are matched by (symbol, window_start) and the affected event_date partitions
are overwritten.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from bmip.common.config import get_settings
from bmip.common.logging import configure_logging, get_logger
from bmip.ml.backfill import date_range, download_kline_day, iter_kline_zip
from bmip.transform.silver import SilverWriter

log = get_logger(__name__)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CACHE = ROOT / "data" / "replay" / "klines"
DEFAULT_MANIFEST_DIR = ROOT / "evidence" / "backfill"


def parse_day(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM-DD, got {value!r}") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Backfill Binance klines into silver")
    parser.add_argument("--start", type=parse_day, required=True, help="first day, inclusive")
    parser.add_argument("--end", type=parse_day, required=True, help="last day, inclusive")
    parser.add_argument(
        "--symbols",
        default=None,
        help="comma-separated symbols (default: MARKET_SYMBOLS)",
    )
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--manifest-dir", type=Path, default=DEFAULT_MANIFEST_DIR)
    parser.add_argument("--no-evidence", action="store_true", help="skip the manifest file")
    parser.add_argument("--dry-run", action="store_true", help="list days without writing")
    return parser


def _symbols(raw: str | None, defaults: tuple[str, ...]) -> tuple[str, ...]:
    if not raw:
        return defaults
    selected = tuple(part.strip().upper() for part in raw.split(",") if part.strip())
    if not selected:
        raise ValueError("--symbols did not contain a symbol")
    return selected


def run_backfill(
    *,
    start: date,
    end: date,
    symbols: tuple[str, ...],
    cache_dir: Path,
    base_url: str | None = None,
    writer: SilverWriter | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    if start > end:
        raise ValueError("start must be on or before end")
    if end >= datetime.now(UTC).date():
        raise ValueError("end must be before today; Binance Vision files are daily")

    days = list(date_range(start, end))
    if dry_run:
        return {
            "start": start.isoformat(),
            "end": end.isoformat(),
            "symbols": list(symbols),
            "days": len(days),
            "dry_run": True,
        }

    writer = writer or SilverWriter(get_settings())
    writer.ensure_tables()
    vision_base = base_url or get_settings().binance_vision_base_url

    started = time.monotonic()
    counts: dict[str, int] = {symbol: 0 for symbol in symbols}
    failures: list[dict[str, str]] = []
    total = 0

    for day in days:
        for symbol in symbols:
            try:
                archive = download_kline_day(
                    day,
                    symbol,
                    cache_dir,
                    vision_base,
                )
                bars = list(iter_kline_zip(archive, symbol))
                written = writer.upsert_ohlcv(bars)
                counts[symbol] += written
                total += written
                log.info(
                    "backfilled kline day",
                    extra={
                        "ctx_date": day.isoformat(),
                        "ctx_symbol": symbol,
                        "ctx_rows": written,
                    },
                )
            except Exception as exc:  # noqa: BLE001 - keep the remaining days running
                failures.append(
                    {
                        "day": day.isoformat(),
                        "symbol": symbol,
                        "error": str(exc),
                    }
                )
                log.warning(
                    "kline backfill failed",
                    extra={
                        "ctx_date": day.isoformat(),
                        "ctx_symbol": symbol,
                        "ctx_error": str(exc),
                    },
                )

    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "symbols": list(symbols),
        "days": len(days),
        "rows": total,
        "counts": counts,
        "failures": failures,
        "duration_seconds": round(time.monotonic() - started, 2),
        "dry_run": False,
    }


def write_manifest(result: dict[str, Any], manifest_dir: Path) -> Path:
    manifest_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = manifest_dir / f"binance_klines_{stamp}.json"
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
            start=args.start,
            end=args.end,
            symbols=_symbols(args.symbols, settings.market_symbols),
            cache_dir=args.cache_dir,
            base_url=settings.binance_vision_base_url,
            dry_run=args.dry_run,
        )
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        print(json.dumps({"status": "failed", "error": str(exc)}), file=sys.stderr)
        return 1

    if not args.no_evidence and not result.get("dry_run"):
        result["manifest"] = str(write_manifest(result, args.manifest_dir))
    print(json.dumps(result, indent=2))
    return 1 if result.get("failures") else 0


if __name__ == "__main__":
    raise SystemExit(main())
