from datetime import UTC, datetime, timedelta

import pytest

from bmip.serving.freshness import (
    OK,
    STALE,
    UNKNOWN,
    WARN,
    classify,
    clock_for,
    compute,
    hour_end,
    iso,
    parse_as_of,
)


@pytest.mark.parametrize(
    ("age", "slo", "expected"),
    [
        (0, 5400, OK),
        (5400, 5400, OK),
        (5401, 5400, WARN),
        (10800, 5400, WARN),
        (10801, 5400, STALE),
        (None, 5400, UNKNOWN),
    ],
)
def test_classify_thresholds(age, slo, expected):
    assert classify(age, slo) == expected


def test_classify_negative_age_is_clamped_not_counted_as_stale():
    assert classify(-30, 60) == OK


def test_hour_end_is_one_hour_after_window_start():
    start = datetime(2026, 11, 10, 16, 0, tzinfo=UTC)
    assert hour_end(start) == datetime(2026, 11, 10, 17, 0, tzinfo=UTC)


def test_compute_uses_the_given_clock():
    data_ts = datetime(2026, 11, 10, 17, 0, tzinfo=UTC)
    now = data_ts + timedelta(minutes=5)
    fresh = compute("market", data_ts, 5400, now=now)
    assert fresh.age_seconds == 300
    assert fresh.status == OK
    assert fresh.clock == "live"
    assert fresh.as_dict()["data_ts"] == "2026-11-10T17:00:00Z"


def test_compute_without_data_is_unknown_not_stale():
    fresh = compute("sentiment", None, 5400)
    assert fresh.status == UNKNOWN
    assert fresh.age_seconds is None


def test_parse_as_of_accepts_z_and_rejects_junk():
    parsed = parse_as_of("2026-11-10T16:00:00Z")
    assert parsed == datetime(2026, 11, 10, 16, 0, tzinfo=UTC)
    assert parse_as_of("not-a-date") is None
    assert parse_as_of("") is None


def test_clock_for_labels_replay():
    explicit = datetime(2026, 11, 10, 16, 0, tzinfo=UTC)
    assert clock_for(explicit) == (explicit, "replay")
    now, clock = clock_for(None)
    assert clock == "live"
    assert abs((now - datetime.now(UTC)).total_seconds()) < 5


def test_iso_normalises_to_utc_z():
    assert iso(datetime(2026, 11, 10, 16, 0)) == "2026-11-10T16:00:00Z"
    assert iso(None) is None


def test_loader_freshness_rows_include_topic_and_context_metrics():
    from types import SimpleNamespace

    from bmip.serving.loader import _freshness_rows

    stamp = datetime(2026, 12, 11, 23, tzinfo=UTC)
    rows = [{"window_start": stamp}]
    settings = SimpleNamespace(
        bmip_as_of="2026-12-12T00:30:00Z",
        freshness_market_slo_seconds=5400,
        freshness_sentiment_slo_seconds=5400,
        freshness_sentiment_topic_slo_seconds=5400,
        freshness_context_slo_seconds=5400,
        freshness_quality_slo_seconds=86400,
    )
    result = {
        row["metric"]: row
        for row in _freshness_rows(settings, rows, rows, rows, rows, None)
    }
    for metric in ("sentiment_topic", "context"):
        assert result[metric]["status"] == "ok"
        assert result[metric]["slo_seconds"] == 5400
        assert result[metric]["data_ts"] == "2026-12-12T00:00:00Z"
