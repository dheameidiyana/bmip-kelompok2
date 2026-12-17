from datetime import UTC, datetime

from bmip.serving.loader import (
    _context_hourly_rows,
    _context_price_link_rows,
    _sentiment_topic_rows,
    logical_hash,
)

STAMP = datetime(2026, 12, 12, 0, 0, tzinfo=UTC)


def test_sentiment_topic_rows_normalise_and_filter():
    raw = [
        {
            "topic": "btcusdt",
            "window_start": STAMP,
            "post_count": 2,
            "unique_authors": 2,
            "mean_sentiment": 0.4,
            "top_hashtags": '["btc", "bitcoin"]',
            "sentiment_model_version": "vader",
            "updated_at": STAMP,
        },
        {"topic": "ETHUSDT", "window_start": STAMP, "post_count": 1},
        {
            "topic": "BTCUSDT",
            "window_start": datetime(2026, 12, 13, 0, 0, tzinfo=UTC),
            "post_count": 1,
        },
    ]
    rows = _sentiment_topic_rows(
        raw,
        start=datetime(2026, 12, 12, 0, 0, tzinfo=UTC),
        end=datetime(2026, 12, 13, 0, 0, tzinfo=UTC),
    )
    assert len(rows) == 2
    assert rows[0]["topic"] == "BTCUSDT"
    assert rows[0]["top_hashtags"] == ["btc", "bitcoin"]
    assert {row["topic"] for row in rows} == {"BTCUSDT", "ETHUSDT"}
    assert rows[0]["event_date"] == STAMP.date()


def test_context_hourly_rows_sort_and_normalise_keywords():
    raw = [
        {
            "topic": "btcusdt",
            "window_start": STAMP,
            "category": "technical",
            "direction": "bullish",
            "post_count": 2,
            "share": 0.5,
            "top_keywords": ["upgrade"],
            "updated_at": STAMP,
        },
        {
            "topic": "BTCUSDT",
            "window_start": STAMP,
            "category": "adoption",
            "direction": "neutral",
            "post_count": 1,
            "share": 0.25,
            "top_keywords": '["partnership"]',
            "updated_at": STAMP,
        },
    ]
    rows = _context_hourly_rows(raw, start=None, end=None)
    assert [row["category"] for row in rows] == ["adoption", "technical"]
    assert rows[0]["top_keywords"] == ["partnership"]
    assert rows[1]["topic"] == "BTCUSDT"


def test_context_price_link_rows_normalise_optional_causes():
    raw = [
        {
            "symbol": "btcusdt",
            "window_start": STAMP,
            "next_1h_return": 0.01,
            "price_move": "up",
            "dominant_cause_up": "technical",
            "dominant_cause_down": None,
            "updated_at": STAMP,
        },
        {
            "symbol": "ETHUSDT",
            "window_start": STAMP,
            "next_1h_return": None,
            "price_move": "flat",
            "dominant_cause_up": "",
            "dominant_cause_down": "",
            "updated_at": STAMP,
        },
    ]
    rows = _context_price_link_rows(raw, start=None, end=None)
    assert rows[0]["symbol"] == "BTCUSDT"
    assert rows[0]["dominant_cause_up"] == "technical"
    assert rows[0]["dominant_cause_down"] is None
    assert rows[1]["dominant_cause_up"] is None
    assert rows[1]["dominant_cause_down"] is None


def test_logical_hash_ignores_timestamps_and_is_order_independent():
    rows = [
        {"topic": "BTCUSDT", "window_start": STAMP, "updated_at": STAMP},
        {"topic": "ETHUSDT", "window_start": STAMP, "updated_at": STAMP},
    ]
    reordered = list(reversed(rows))
    reordered[0] = {**reordered[0], "updated_at": None}
    assert logical_hash(rows) == logical_hash(reordered)
