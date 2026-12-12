from __future__ import annotations

import importlib.util
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load():
    spec = importlib.util.spec_from_file_location(
        "backfill_bluesky", ROOT / "scripts" / "backfill_bluesky.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_windows_cover_the_range() -> None:
    module = _load()
    windows = module._windows(date(2026, 12, 9), date(2026, 12, 10), 6)
    assert len(windows) == 8
    assert windows[0][0] == datetime(2026, 12, 9, tzinfo=UTC)
    assert windows[-1][1] == datetime(2026, 12, 11, tzinfo=UTC)


def test_queries_use_market_and_topic_terms() -> None:
    module = _load()
    settings = SimpleNamespace(social_query="crypto")
    queries = module._queries("market,btc", settings)
    assert queries["market"] == "crypto"
    assert "bitcoin" in queries["btc"]


def test_unknown_topic_is_rejected() -> None:
    module = _load()
    settings = SimpleNamespace(social_query="crypto")
    with pytest.raises(ValueError, match="unknown topics"):
        module._queries("market,doge", settings)


def test_dry_run_does_not_touch_the_api() -> None:
    module = _load()
    settings = SimpleNamespace(social_query="crypto")
    result = module.run_backfill(
        settings,
        start=date(2026, 12, 9),
        end=date(2026, 12, 10),
        queries={"market": "crypto"},
        window_hours=12,
        dry_run=True,
    )
    assert result["windows"] == 4
    assert result["requests"] == 4
    assert result["dry_run"] is True


def test_rejects_start_outside_contract_window() -> None:
    module = _load()
    settings = SimpleNamespace(social_query="crypto")
    too_old = datetime.now(UTC).date() - timedelta(days=40)
    with pytest.raises(ValueError, match="contract limit"):
        module.run_backfill(
            settings,
            start=too_old,
            end=too_old + timedelta(days=1),
            queries={"market": "crypto"},
            dry_run=True,
        )
