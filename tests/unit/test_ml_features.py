from __future__ import annotations

from bmip.ml.dataset import (
    CONTEXT_FEATURES,
    MARKET_FEATURES,
    SENTIMENT_FEATURES,
    SENTIMENT_TOPIC_FEATURES,
)
from bmip.ml.features import _online_features, _training_features


def test_online_features_cover_all_five_feature_views() -> None:
    features = _online_features()

    assert f"market_features_1m:{MARKET_FEATURES[0]}" in features
    assert f"sentiment_1h:{SENTIMENT_FEATURES[0]}" in features
    assert f"sentiment_topic_1h:{SENTIMENT_TOPIC_FEATURES[0]}" in features
    assert f"context_1h:{CONTEXT_FEATURES[0]}" in features
    assert "market_features_1m:feature_ts_epoch" in features


def test_training_features_include_text_contract() -> None:
    features = _training_features()

    assert len(features) == 28
    assert f"sentiment_topic_1h:{SENTIMENT_TOPIC_FEATURES[0]}" in features
    assert f"context_1h:{CONTEXT_FEATURES[0]}" in features
