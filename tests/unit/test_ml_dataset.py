from __future__ import annotations

import json

import pandas as pd
import pytest

from bmip.ml.dataset import (
    CONTEXT_FEATURES,
    MARKET_FEATURES,
    SENTIMENT_FEATURES,
    SENTIMENT_TOPIC_FEATURES,
    SYMBOL_FEATURES,
    TEXT_FEATURES,
    feature_columns,
    frame_sha256,
    load_frozen_snapshot,
)


def _frame() -> pd.DataFrame:
    frame = pd.DataFrame(
        {
            "symbol": ["BTCUSDT", "ETHUSDT"],
            "window_start": pd.to_datetime(
                ["2026-12-11T00:00:00Z", "2026-12-11T01:00:00Z"], utc=True
            ),
            "label_start": pd.to_datetime(
                ["2026-12-11T01:00:00Z", "2026-12-11T02:00:00Z"], utc=True
            ),
            "label_end": pd.to_datetime(
                ["2026-12-11T02:00:00Z", "2026-12-11T03:00:00Z"], utc=True
            ),
        }
    )
    for column in (*MARKET_FEATURES, *SENTIMENT_FEATURES, *TEXT_FEATURES):
        frame[column] = [1.0, 2.0]
    for index, column in enumerate((*SYMBOL_FEATURES,)):
        frame[column] = [int(index == 0), int(index == 1)]
    return frame


def test_sentiment_contract_includes_all_thirteen_text_features() -> None:
    columns = feature_columns(include_sentiment=True)

    assert len(TEXT_FEATURES) == 13
    assert len(columns) == 33
    assert set(TEXT_FEATURES) <= set(columns)
    assert set(SENTIMENT_TOPIC_FEATURES) <= set(columns)
    assert set(CONTEXT_FEATURES) <= set(columns)


def test_market_only_contract_stays_market_and_symbol_features() -> None:
    columns = feature_columns(include_sentiment=False)

    assert len(columns) == 15
    assert not set(TEXT_FEATURES) & set(columns)


def test_frozen_snapshot_uses_the_feature_list_recorded_in_metadata(tmp_path) -> None:
    frame = _frame()
    old_columns = (*MARKET_FEATURES, *SYMBOL_FEATURES, *SENTIMENT_FEATURES)
    snapshot_path = tmp_path / "mart_ml_old.parquet"
    metadata_path = tmp_path / "dataset_old.json"
    frame.to_parquet(snapshot_path, index=False)
    metadata_path.write_text(
        json.dumps(
            {
                "dataset_id": "mart_ml@old",
                "snapshot_id": "old",
                "sha256": frame_sha256(frame, old_columns),
                "row_count": len(frame),
                "counts": {"BTCUSDT": 1, "ETHUSDT": 1},
                "start": "2026-12-11T00:00:00+00:00",
                "end": "2026-12-11T01:00:00+00:00",
                "feature_columns": list(old_columns),
            }
        ),
        encoding="utf-8",
    )

    snapshot = load_frozen_snapshot(snapshot_path, metadata_path)

    assert snapshot.row_count == 2
    assert snapshot.sha256 == frame_sha256(frame, old_columns)


def test_frozen_snapshot_rejects_missing_recorded_columns(tmp_path) -> None:
    frame = _frame().drop(columns=["ctx_macro_1h"])
    snapshot_path = tmp_path / "mart_ml_bad.parquet"
    metadata_path = tmp_path / "dataset_bad.json"
    frame.to_parquet(snapshot_path, index=False)
    metadata_path.write_text(
        json.dumps(
            {
                "dataset_id": "mart_ml@bad",
                "snapshot_id": "bad",
                "sha256": "0" * 64,
                "row_count": len(frame),
                "counts": {"BTCUSDT": 1, "ETHUSDT": 1},
                "start": "2026-12-11T00:00:00+00:00",
                "end": "2026-12-11T01:00:00+00:00",
                "feature_columns": list(feature_columns(include_sentiment=True)),
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(RuntimeError, match="ctx_macro_1h"):
        load_frozen_snapshot(snapshot_path, metadata_path)
