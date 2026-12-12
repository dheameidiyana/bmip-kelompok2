from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load():
    spec = importlib.util.spec_from_file_location(
        "backfill_binance", ROOT / "scripts" / "backfill_binance.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_parse_day_accepts_iso_date() -> None:
    module = _load()
    assert module.parse_day("2026-12-10") == date(2026, 12, 10)


def test_symbols_are_normalized() -> None:
    module = _load()
    assert module._symbols("btc, eth ", ("BTCUSDT",)) == ("BTC", "ETH")


def test_dry_run_counts_days_without_writing() -> None:
    module = _load()
    result = module.run_backfill(
        start=date(2026, 12, 9),
        end=date(2026, 12, 11),
        symbols=("BTCUSDT", "ETHUSDT"),
        cache_dir=Path("unused"),
        dry_run=True,
    )
    assert result["days"] == 3
    assert result["dry_run"] is True
    assert result["symbols"] == ["BTCUSDT", "ETHUSDT"]


def test_rejects_reversed_range() -> None:
    module = _load()
    with pytest.raises(ValueError, match="start must be on or before end"):
        module.run_backfill(
            start=date(2026, 12, 11),
            end=date(2026, 12, 9),
            symbols=("BTCUSDT",),
            cache_dir=Path("unused"),
            dry_run=True,
        )
