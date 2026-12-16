from __future__ import annotations

from datetime import UTC, datetime

from bmip.api.models import PredictRequest
from bmip.ml.dataset import feature_columns
from bmip.ml.predictor import VolatilityPredictor


def _predictor() -> VolatilityPredictor:
    predictor = VolatilityPredictor.__new__(VolatilityPredictor)
    predictor.features = feature_columns(include_sentiment=True)
    predictor.cache = {}
    return predictor


def _row() -> dict[str, object]:
    row = {feature: 1.0 for feature in feature_columns(include_sentiment=True)}
    for feature in feature_columns(include_sentiment=True):
        if feature.startswith("symbol_"):
            row[feature] = int(feature == "symbol_BTCUSDT")
    row["window_start"] = datetime(2026, 12, 11, 23, tzinfo=UTC)
    return row


def test_predictor_refuses_to_silently_zero_a_missing_text_feature() -> None:
    predictor = _predictor()
    predictor.cache = {"BTCUSDT": _row()}
    predictor.cache["BTCUSDT"].pop("ctx_macro_1h")

    assert predictor._row(PredictRequest(symbol="BTCUSDT"), feature_ts=datetime.now(UTC)) is None


def test_predictor_accepts_a_complete_feature_row() -> None:
    predictor = _predictor()
    predictor.cache = {"BTCUSDT": _row()}

    row = predictor._row(PredictRequest(symbol="BTCUSDT"), feature_ts=datetime.now(UTC))

    assert row is not None
    assert row["topic_sent_mean_1h"] == 1.0
    assert row["symbol_BTCUSDT"] == 1
