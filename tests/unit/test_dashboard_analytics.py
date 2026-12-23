from __future__ import annotations

import numpy as np
import pandas as pd

from bmip.dashboard import analytics


def _frame(symbol: str, hours: int = 60, base: float = 100.0) -> pd.DataFrame:
    rng = np.random.default_rng(abs(hash(symbol)) % (2**32))
    steps = rng.normal(0.0, 0.005, hours)
    close = base * np.exp(np.cumsum(steps))
    return pd.DataFrame(
        {
            "window_start": pd.date_range("2026-11-01", periods=hours, freq="h"),
            "close": close,
            "realized_vol_1h": np.abs(steps),
        }
    )


def test_log_returns_first_row_is_nan():
    frame = _frame("BTCUSDT", 10)
    returns = analytics.log_returns(frame)
    assert np.isnan(returns.iloc[0])
    assert returns.iloc[1:].notna().all()


def test_align_close_inner_join():
    frames = {"BTCUSDT": _frame("BTCUSDT", 5), "ETHUSDT": _frame("ETHUSDT", 5).iloc[1:]}
    aligned = analytics.align_close(frames)
    assert list(aligned.columns) == ["BTCUSDT", "ETHUSDT"]
    assert len(aligned) == 4


def test_correlation_matrix_has_diagonal_one():
    frames = {name: _frame(name, 60) for name in ("BTCUSDT", "ETHUSDT", "BNBUSDT")}
    matrix = analytics.correlation_matrix(analytics.returns_frame(frames))
    assert matrix.shape == (3, 3)
    assert np.allclose(np.diag(matrix), 1.0)


def test_sample_status_gate():
    assert analytics.sample_status(23) == "insufficient"
    assert analytics.sample_status(24) == "small"
    assert analytics.sample_status(48) == "full"


def test_insufficient_data_returns_empty_correlation():
    frames = {name: _frame(name, 5) for name in ("BTCUSDT", "ETHUSDT")}
    assert analytics.correlation_matrix(analytics.returns_frame(frames)).empty


def test_rolling_correlation_length():
    frames = {name: _frame(name, 60) for name in ("BTCUSDT", "ETHUSDT")}
    rolling = analytics.rolling_correlation(
        analytics.returns_frame(frames), "BTCUSDT", "ETHUSDT", 24
    )
    assert not rolling.empty
    assert rolling["correlation"].between(-1, 1).all()


def test_lead_lag_range():
    frames = {name: _frame(name, 60) for name in ("BTCUSDT", "ETHUSDT")}
    lag = analytics.lead_lag(analytics.returns_frame(frames), "BTCUSDT", "ETHUSDT", max_lag=3)
    assert list(lag["lag"]) == [-3, -2, -1, 0, 1, 2, 3]


def test_normalized_starts_at_100():
    frame = _frame("BTCUSDT", 10)
    values = analytics.normalized(frame)
    assert round(float(values.iloc[0]), 6) == 100.0


def test_context_cause_summary_tracks_up_and_down_dominant_causes():
    rows = [
        {
            "price_move": "up",
            "dominant_cause_up": "technical",
            "dominant_cause_down": "sentiment_hype",
        },
        {
            "price_move": "up",
            "dominant_cause_up": "technical",
            "dominant_cause_down": "sentiment_hype",
        },
        {
            "price_move": "down",
            "dominant_cause_up": "macro",
            "dominant_cause_down": "security_incident",
        },
        {"price_move": "down", "dominant_cause_up": None, "dominant_cause_down": None},
        {"price_move": "flat", "dominant_cause_up": "macro", "dominant_cause_down": "macro"},
    ]
    summary = analytics.context_cause_summary(rows)
    assert list(summary.columns) == ["cause", "up_count", "down_count", "total"]
    assert summary.iloc[0]["cause"] == "technical"
    assert summary.iloc[0]["up_count"] == 2
    assert summary.iloc[0]["down_count"] == 0
    down = summary.set_index("cause").loc["security_incident"]
    assert down["down_count"] == 1
    assert "macro" not in set(summary["cause"])


def test_context_cause_summary_has_explicit_empty_state():
    summary = analytics.context_cause_summary([])
    assert summary.empty
    assert list(summary.columns) == ["cause", "up_count", "down_count", "total"]


def test_context_keyword_ranking_counts_and_limits():
    rows = [
        {"top_keywords": ["quantum", "upgrade"]},
        {"top_keywords": ["quantum", "fear"]},
    ]
    ranking = analytics.context_keyword_ranking(rows, top=2)
    assert list(ranking.columns) == ["keyword", "count"]
    assert list(ranking["keyword"]) == ["quantum", "fear"]
    assert list(ranking["count"]) == [2, 1]
    assert analytics.context_keyword_ranking([], top=5).empty


def test_panel_state_flags_lake_freshness_stale():
    state = analytics.panel_state(
        {
            "meta": {
                "source": "lake",
                "stale": False,
                "freshness": {"status": "stale"},
            }
        }
    )
    assert state["source"] == "lake"
    assert state["stale"] is False
    assert state["freshness"] == "stale"
    assert state["level"] == "warning"
    assert "freshness stale" in state["message"]


def test_panel_state_flags_serving_fallback():
    state = analytics.panel_state(
        {
            "meta": {
                "source": "serving",
                "stale": True,
                "freshness": {"status": "ok"},
            }
        }
    )
    assert state["level"] == "warning"
    assert "serving fallback" in state["message"]


def test_latest_topic_table_picks_latest_row_per_topic():
    payloads = {
        "BTCUSDT": {
            "data": [
                {
                    "window_start": "2026-11-13T13:00:00Z",
                    "post_count": 1,
                    "unique_authors": 1,
                    "mean_sentiment": 0.1,
                    "positive_share": 1.0,
                    "negative_share": 0.0,
                    "sentiment_model_version": "vader",
                },
                {
                    "window_start": "2026-11-13T14:00:00Z",
                    "post_count": 2,
                    "unique_authors": 2,
                    "mean_sentiment": -0.4,
                    "positive_share": 0.0,
                    "negative_share": 1.0,
                    "sentiment_model_version": "vader",
                },
            ],
            "meta": {
                "source": "lake",
                "stale": False,
                "freshness": {"status": "stale"},
            },
        },
        "MARKET": {
            "data": [
                {
                    "window_start": "2026-11-13T14:00:00Z",
                    "post_count": 5,
                    "unique_authors": 4,
                    "mean_sentiment": 0.2,
                    "positive_share": 0.6,
                    "negative_share": 0.2,
                    "sentiment_model_version": "vader",
                }
            ],
            "meta": {
                "source": "serving",
                "stale": True,
                "freshness": {"status": "ok"},
            },
        },
    }
    table = analytics.latest_topic_table(payloads)
    assert list(table["topic"]) == ["BTCUSDT", "MARKET"]
    btc = table.set_index("topic").loc["BTCUSDT"]
    assert btc["window_start"] == "2026-11-13T14:00:00Z"
    assert btc["post_count"] == 2
    assert btc["mean_sentiment"] == -0.4
    assert btc["source"] == "lake"
    assert btc["freshness"] == "stale"
    market = table.set_index("topic").loc["MARKET"]
    assert market["source"] == "serving"
    assert market["freshness"] == "ok"


def test_latest_topic_table_has_explicit_empty_state():
    table = analytics.latest_topic_table({"BTCUSDT": {"data": []}})
    assert table.empty
    assert list(table.columns) == [
        "topic",
        "window_start",
        "post_count",
        "unique_authors",
        "mean_sentiment",
        "positive_share",
        "negative_share",
        "sentiment_model_version",
        "source",
        "freshness",
    ]


def test_model_insight_reports_version_alias_metrics_and_prediction_symbol():
    text = analytics.model_insight(
        {
            "status": "available",
            "version": "3",
            "alias": "champion",
            "metrics": {
                "latest_prediction_symbol": "BTCUSDT",
                "test": {"mae": 0.0002471314},
                "gate": {"mae_improvement": 0.079848},
            },
        }
    )
    assert "Model v3 (champion)" in text
    assert "prediksi BTCUSDT" in text
    assert "test MAE 0.0002471314" in text
    assert "gate +7.98%" in text


def test_model_insight_has_explicit_not_available_state():
    assert analytics.model_insight(None) == "Belum ada model champion yang terdaftar."
    assert (
        analytics.model_insight({"status": "not_available"})
        == "Belum ada model champion yang terdaftar."
    )
