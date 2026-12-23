from __future__ import annotations

import importlib.util
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("api_evidence", ROOT / "scripts" / "api_evidence.py")
assert SPEC is not None and SPEC.loader is not None
api_evidence = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(api_evidence)


def _row(window_start: str, rv: float) -> dict[str, object]:
    return {"window_start": window_start, "realized_vol_1h": rv}


def test_window_slice_keeps_only_rows_inside_the_range() -> None:
    api_map = {
        "2026-12-01T00:00:00+00:00": _row("2026-12-01T00:00:00+00:00", 0.001),
        "2026-12-05T00:00:00+00:00": _row("2026-12-05T00:00:00+00:00", 0.002),
        "2026-12-10T00:00:00+00:00": _row("2026-12-10T00:00:00+00:00", 0.003),
    }
    start = datetime(2026, 12, 5, tzinfo=UTC)
    end = datetime(2026, 12, 10, tzinfo=UTC)
    sliced = api_evidence._slice_window(api_map, start, end)
    assert list(sliced) == [
        "2026-12-05T00:00:00+00:00",
        "2026-12-10T00:00:00+00:00",
    ]


def test_compare_maps_passes_for_matching_api_serving_and_gold() -> None:
    key = "2026-12-05T00:00:00+00:00"
    api_map = {key: _row(key, 0.002)}
    db_map = {key: _row(key, 0.002)}
    gold_map = {key: _row(key, 0.002)}
    result = api_evidence._compare_maps(api_map, db_map, gold_map)
    assert result["passed"] is True
    assert result["mismatches"] == []
    assert result["gold_mismatch"] == []


def test_compare_maps_fails_when_serving_differs_from_api_or_gold() -> None:
    key = "2026-12-05T00:00:00+00:00"
    api_map = {key: _row(key, 0.002)}
    db_map = {key: _row(key, 0.003)}
    gold_map = {key: _row(key, 0.004)}
    result = api_evidence._compare_maps(api_map, db_map, gold_map)
    assert result["passed"] is False
    assert result["mismatches"][0]["api"] == 0.002
    assert result["gold_mismatch"][0]["gold"] == 0.004
