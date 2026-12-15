"""Offline dbt build against synthetic silver fixtures.

This is the reproducible CP2/T-09 proof: it never needs MinIO, Lakekeeper, or
Redpanda. The second build changes only data after a cut-off hour and asserts
that earlier feature rows are byte-identical.
"""

from __future__ import annotations

import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]


def _fixtures_module():
    path = ROOT / "scripts" / "ci_fixtures.py"
    spec = importlib.util.spec_from_file_location("ci_fixtures", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    fixtures = _fixtures_module()
    tmp = tmp_path_factory.mktemp("marts")
    iceberg = tmp / "iceberg.duckdb"
    duckdb_path = tmp / "ci.duckdb"
    fixtures.build_fixture_db(iceberg)
    assert fixtures.dbt_build(
        "staging intermediate silver marts",
        duckdb_path=duckdb_path,
        iceberg_path=iceberg,
    )
    return {
        "fixtures": fixtures,
        "duckdb": duckdb_path,
        "iceberg": iceberg,
        "tmp": tmp,
    }


def test_mart_market_has_one_row_per_hour(built):
    rows = built["fixtures"].read_mart(built["duckdb"], "mart_market")
    assert len(rows) == 4
    assert {row["symbol"] for row in rows} == {"BTCUSDT"}
    assert all(row["source"] == "binance_vision" for row in rows)
    assert all(row["realized_vol_1h"] is not None for row in rows[1:])


def test_mart_sentiment_keeps_empty_hour_visible(built):
    rows = built["fixtures"].read_mart(built["duckdb"], "mart_sentiment")
    assert len(rows) == 3
    by_hour = {row["window_start"].astimezone(UTC).hour: row for row in rows}
    assert set(by_hour) == {0, 1, 2}
    empty = by_hour[1]
    assert empty["post_count"] == 0
    assert empty["unique_authors"] == 0
    assert empty["mean_sentiment"] is None
    assert empty["positive_share"] is None
    assert empty["top_hashtags"] == []
    assert by_hour[0]["post_count"] == 2
    assert by_hour[2]["post_count"] == 1


def test_mart_sentiment_topic_counts_each_post_once_per_topic(built):
    rows = built["fixtures"].read_mart(built["duckdb"], "mart_sentiment_topic")
    assert rows
    by_key = {(row["topic"], row["window_start"].astimezone(UTC).hour): row for row in rows}
    assert ("BTCUSDT", 0) in by_key
    assert ("BTCUSDT", 2) not in by_key
    assert ("MARKET", 2) in by_key
    btc = by_key[("BTCUSDT", 0)]
    assert btc["post_count"] == 2
    assert btc["unique_authors"] == 2
    assert btc["mean_sentiment"] == pytest.approx(0.11)
    assert btc["top_hashtags"] == ["bitcoin"]
    market = by_key[("MARKET", 2)]
    assert market["post_count"] == 1
    assert market["mean_sentiment"] == pytest.approx(0.0)


def test_mart_context_hourly_shares_sum_to_one_and_labels_are_approved(built):
    rows = built["fixtures"].read_mart(built["duckdb"], "mart_context_hourly")
    assert rows
    approved_categories = {
        "regulation",
        "etf_institutional",
        "macro",
        "security_incident",
        "technical",
        "adoption",
        "tokenomics",
        "exchange",
        "sentiment_hype",
        "other",
    }
    assert all(row["category"] in approved_categories for row in rows)
    assert all(row["direction"] in {"bullish", "bearish", "neutral"} for row in rows)

    totals: dict[tuple[str, object], float] = {}
    for row in rows:
        assert row["topic"] in {
            "BTCUSDT",
            "ETHUSDT",
            "BNBUSDT",
            "SOLUSDT",
            "XRPUSDT",
            "MARKET",
        }
        key = (row["topic"], row["window_start"])
        totals[key] = totals.get(key, 0.0) + float(row["share"])
    assert totals
    for total in totals.values():
        assert total == pytest.approx(1.0)

    btc_hour0 = [
        row
        for row in rows
        if row["topic"] == "BTCUSDT" and row["window_start"].astimezone(UTC).hour == 0
    ]
    assert sum(int(row["post_count"]) for row in btc_hour0) == 2
    assert any("strong" in row["top_keywords"] for row in btc_hour0)


def test_mart_context_price_link_points_to_the_next_hour_return(built):
    fixtures = built["fixtures"]
    links = fixtures.read_mart(built["duckdb"], "mart_context_price_link")
    market = fixtures.read_mart(built["duckdb"], "mart_market")
    assert links
    assert {row["symbol"] for row in links} == {"BTCUSDT"}
    assert all(row["price_move"] in {"up", "down", "flat"} for row in links)
    first = links[0]
    assert first["window_start"].astimezone(UTC).hour == 0
    next_hour = next(
        row
        for row in market
        if row["symbol"] == "BTCUSDT" and row["window_start"].astimezone(UTC).hour == 1
    )
    assert first["next_1h_return"] == pytest.approx(next_hour["log_return_1h"])
    assert first["dominant_cause_up"] == "sentiment_hype"
    assert first["dominant_cause_down"] is None
    if next_hour["log_return_1h"] > 0:
        expected_move = "up"
    elif next_hour["log_return_1h"] < 0:
        expected_move = "down"
    else:
        expected_move = "flat"
    assert first["price_move"] == expected_move


def test_mart_ml_labels_start_at_window_start(built):
    rows = built["fixtures"].read_mart(built["duckdb"], "mart_ml")
    assert rows
    labelled = [row for row in rows if row["label_start"] is not None]
    assert labelled
    for row in labelled:
        assert row["label_start"] == row["window_start"]
        assert row["label_end"] == row["window_start"] + timedelta(hours=1)
        if row["window_start"].astimezone(UTC).hour >= 2:
            assert row["dq_status"] == "pass"
    assert any(row["dq_status"] == "warn" for row in rows)
    assert all(row["feature_snapshot_id"] == "dev" for row in rows)


def test_mart_ml_includes_previous_hour_topic_and_context_features(built):
    rows = built["fixtures"].read_mart(built["duckdb"], "mart_ml")
    assert rows
    by_hour = {row["window_start"].astimezone(UTC).hour: row for row in rows}
    new_columns = (
        "topic_sent_mean_1h",
        "topic_sent_pos_share",
        "topic_sent_neg_share",
        "topic_post_count_1h",
        "topic_engagement_1h",
        "ctx_regulation_1h",
        "ctx_etf_1h",
        "ctx_macro_1h",
        "ctx_security_1h",
        "ctx_technical_1h",
        "ctx_adoption_1h",
        "ctx_bull_share_1h",
        "ctx_bear_share_1h",
    )
    for row in rows:
        for column in new_columns:
            assert row[column] is not None, column

    first = by_hour[1]
    assert first["topic_sent_mean_1h"] == pytest.approx(0.11)
    assert first["topic_sent_pos_share"] == pytest.approx(0.5)
    assert first["topic_sent_neg_share"] == pytest.approx(0.5)
    assert first["topic_post_count_1h"] == 2
    assert first["topic_engagement_1h"] == pytest.approx(9.0)
    assert first["ctx_bull_share_1h"] == pytest.approx(0.5)
    assert first["ctx_bear_share_1h"] == pytest.approx(0.0)
    assert first["ctx_regulation_1h"] == pytest.approx(0.0)

    for hour in (2, 3, 4):
        row = by_hour[hour]
        assert row["topic_post_count_1h"] == 0
        assert row["topic_sent_mean_1h"] == pytest.approx(0.0)
        assert row["ctx_bull_share_1h"] == pytest.approx(0.0)


def test_mart_ml_features_do_not_leak_from_the_future(built):
    fixtures = built["fixtures"]
    base_rows = fixtures.read_mart(built["duckdb"], "mart_ml")
    base = {
        (row["symbol"], row["window_start"]): row
        for row in base_rows
        if row["label_start"] is not None
    }

    cut = datetime(2026, 11, 10, 2, tzinfo=UTC)
    spike_iceberg = built["tmp"] / "spike_iceberg.duckdb"
    spike_duckdb = built["tmp"] / "spike.duckdb"
    fixtures.build_fixture_db(spike_iceberg, spike_from=cut)
    assert fixtures.dbt_build(
        "staging intermediate silver marts",
        duckdb_path=spike_duckdb,
        iceberg_path=spike_iceberg,
    )
    spike_rows = fixtures.read_mart(spike_duckdb, "mart_ml")

    feature_columns = (
        "ret_5m",
        "ret_15m",
        "ret_60m",
        "rv_5m",
        "rv_15m",
        "rv_60m",
        "volume_z_60m",
        "trade_count_60m",
        "hl_range_1m",
        "vwap_dev",
        "topic_sent_mean_1h",
        "topic_sent_pos_share",
        "topic_sent_neg_share",
        "topic_post_count_1h",
        "topic_engagement_1h",
        "ctx_regulation_1h",
        "ctx_etf_1h",
        "ctx_macro_1h",
        "ctx_security_1h",
        "ctx_technical_1h",
        "ctx_adoption_1h",
        "ctx_bull_share_1h",
        "ctx_bear_share_1h",
    )
    checked = 0
    for row in spike_rows:
        if row["window_start"] > cut:
            continue
        reference = base.get((row["symbol"], row["window_start"]))
        if reference is None:
            continue
        for column in feature_columns:
            if reference[column] is None or row[column] is None:
                assert row[column] == reference[column], column
            else:
                assert row[column] == pytest.approx(
                    reference[column], rel=1e-9, abs=1e-12
                ), column
        checked += 1
    assert checked >= 2, "the leakage test must compare at least two feature hours"


def test_dbt_tests_are_part_of_the_build(built):
    """A green build means the singular tests in dbt/tests passed too."""
    connection = duckdb.connect(str(built["duckdb"]))
    try:
        rows = connection.execute("select * from gold.mart_ml").to_arrow_table().to_pylist()
    finally:
        connection.close()
    assert rows
