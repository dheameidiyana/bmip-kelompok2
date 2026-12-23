"""Offline checks for BAB IV 4.8 (security) and 4.9 (governance).

These tests need no Docker services: they prove the audit action mapping,
bronze->silver lineage emission, registry ownership/classification, and the
retention policy declared by the catalogue.
"""

from __future__ import annotations

import json
from pathlib import Path

from bmip.api.audit import action_for
from bmip.lineage.events import dataset_ref
from bmip.lineage.hooks import emit_edges
from bmip.serving.registry import load_registry


def test_audit_action_mapping_covers_admin_predict_and_read() -> None:
    assert action_for("POST", "/v1/admin/backfill") == "backfill"
    assert action_for("POST", "/v1/admin/catalog/reload") == "catalog-reload"
    assert action_for("POST", "/v1/admin/keys/abc12345/rotate") == "key-rotate"
    assert action_for("POST", "/v1/predict") == "predict"
    assert action_for("GET", "/v1/predict") == "read"
    assert action_for("GET", "/v1/market/latest") == "read"


def test_emit_edges_records_bronze_to_silver_event(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("OPENLINEAGE_SPOOL_DIR", str(tmp_path))
    monkeypatch.delenv("OPENLINEAGE_URL", raising=False)
    monkeypatch.delenv("OPENLINEAGE_DISABLED", raising=False)
    monkeypatch.delenv("POSTGRES_CORE_DSN", raising=False)

    count = emit_edges(
        "transform-silver",
        [
            (
                [dataset_ref("bronze", "market_trade_raw")],
                [dataset_ref("silver", "market_trades")],
                "market_trades",
            )
        ],
        run_id="run-bab4",
    )

    assert count == 1
    files = list(tmp_path.glob("events_*.jsonl"))
    assert len(files) == 1
    event = json.loads(files[0].read_text(encoding="utf-8").splitlines()[0])
    assert event["eventType"] == "COMPLETE"
    assert event["job"]["name"] == "transform-silver.market_trades"
    assert event["inputs"][0]["name"] == "bronze.db/market_trade_raw"
    assert event["outputs"][0]["name"] == "silver.db/market_trades"


def test_registry_ownership_classification_and_retention_policy() -> None:
    datasets = load_registry()
    assert len(datasets) == 16
    expected_retention = {"bronze": 14, "silver": 30, "gold": 90}
    for dataset in datasets:
        assert dataset.owner, dataset.id
        assert dataset.classification in {
            "internal",
            "restricted",
            "confidential",
            "pii",
        }, dataset.id
        if dataset.layer in expected_retention:
            assert dataset.retention_days == expected_retention[dataset.layer], dataset.id
