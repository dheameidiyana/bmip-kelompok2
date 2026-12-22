"""Tests for batch idempotency, retry, and failure metadata."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from bmip.common.config import Settings
from bmip.ingestion import pipeline
from bmip.ingestion.ledger import BatchRun

NOW = datetime(2026, 11, 10, 14, 0, tzinfo=UTC)


def _record(checksum_char: str = "a") -> dict[str, object]:
    return {
        "created_at": NOW,
        "payload_hash": checksum_char * 64,
    }


class _FakeWriter:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.rows: list[dict[str, object]] = []

    def append_social(self, rows: list[dict[str, object]]) -> int:
        if self.fail:
            raise RuntimeError("bronze write failed")
        self.rows.extend(rows)
        return len(rows)


def _settings(monkeypatch) -> Settings:
    monkeypatch.setenv("POSTGRES_PASSWORD", "pw")
    return Settings.from_env()


def _patch_ledger(monkeypatch, existing: BatchRun | None = None):
    calls: dict[str, list[tuple[object, ...]]] = {
        "get": [],
        "begin": [],
        "finish": [],
        "watermark": [],
    }

    def get_batch(dsn, batch_id):
        calls["get"].append((dsn, batch_id))
        return existing

    def begin_batch(*args):
        calls["begin"].append(args)

    def finish_batch(*args):
        calls["finish"].append(args)

    def advance_watermark(*args):
        calls["watermark"].append(args)

    monkeypatch.setattr(pipeline, "get_batch", get_batch)
    monkeypatch.setattr(pipeline, "begin_batch", begin_batch)
    monkeypatch.setattr(pipeline, "finish_batch", finish_batch)
    monkeypatch.setattr(pipeline, "advance_watermark", advance_watermark)
    monkeypatch.setattr(
        pipeline,
        "build_social_row",
        lambda record, batch_id, raw: {
            "batch_id": batch_id,
            "payload_hash": record["payload_hash"],
        },
    )
    return calls


def _run(settings: Settings, writer: _FakeWriter) -> pipeline.BatchResult:
    record = _record()
    return pipeline._run_batch(
        settings,
        [record],
        ["{}"],
        "bluesky",
        "bronze.social_post_raw",
        writer,
        False,
        0,
    )


def _batch_id(checksum: str) -> str:
    return f"social-bluesky-{NOW:%Y%m%dT%H%M%S}-{checksum[:8]}"


def test_identical_rerun_is_skipped_without_writing(monkeypatch) -> None:
    settings = _settings(monkeypatch)
    record = _record()
    checksum = pipeline.records_checksum([record["payload_hash"]])
    existing = BatchRun(
        _batch_id(checksum),
        "bluesky",
        NOW,
        NOW,
        3,
        checksum,
        "succeeded",
    )
    calls = _patch_ledger(monkeypatch, existing)
    writer = _FakeWriter()

    result = _run(settings, writer)

    assert result.status == pipeline.IDENTICAL
    assert result.row_count == 3
    assert writer.rows == []
    assert calls["begin"] == []
    assert calls["finish"][0][2] == pipeline.IDENTICAL
    assert calls["finish"][0][3] == 3
    assert len(calls["watermark"]) == 1


def test_failed_batch_is_retried_instead_of_skipped(monkeypatch) -> None:
    settings = _settings(monkeypatch)
    record = _record()
    checksum = pipeline.records_checksum([record["payload_hash"]])
    existing = BatchRun(
        _batch_id(checksum),
        "bluesky",
        NOW,
        NOW,
        0,
        checksum,
        "failed",
    )
    calls = _patch_ledger(monkeypatch, existing)
    writer = _FakeWriter()

    result = _run(settings, writer)

    assert result.status == "succeeded"
    assert len(writer.rows) == 1
    assert len(calls["begin"]) == 1
    assert calls["finish"][0][2] == "succeeded"
    assert calls["finish"][0][3] == 1


def test_changed_checksum_is_processed_as_new_batch(monkeypatch) -> None:
    settings = _settings(monkeypatch)
    existing = BatchRun(
        "social-bluesky-old",
        "bluesky",
        NOW,
        NOW,
        1,
        "b" * 64,
        "succeeded",
    )
    calls = _patch_ledger(monkeypatch, existing)
    writer = _FakeWriter()

    result = _run(settings, writer)

    assert result.status == "succeeded"
    assert len(writer.rows) == 1
    assert len(calls["begin"]) == 1


def test_batch_failure_marks_ledger_failed_and_does_not_advance_watermark(
    monkeypatch,
) -> None:
    settings = _settings(monkeypatch)
    calls = _patch_ledger(monkeypatch, None)
    writer = _FakeWriter(fail=True)

    with pytest.raises(RuntimeError, match="bronze write failed"):
        _run(settings, writer)

    assert calls["finish"][0][2] == "failed"
    assert calls["finish"][0][3] == 0
    assert calls["watermark"] == []
