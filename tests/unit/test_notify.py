"""The notifier is the only place that formats an alert message (W2-B)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "bmip_notify", ROOT / "deploy" / "notify" / "notify.py"
)
notify = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(notify)


def _alert(status: str = "firing") -> dict:
    return {
        "status": status,
        "labels": {
            "alertname": "BmipConsumerLagHigh",
            "severity": "warning",
            "alert_class": "stream-lag",
            "owner": "vio",
            "run_id": "run-20261119T1200",
        },
        "annotations": {
            "summary": "Consumer lag 5000 pesan",
            "description": "Processor tertinggal lebih dari 1000 pesan.",
            "impact": "Silver dan gold akan terlambat.",
            "first_step": "Cek lag per partisi.",
            "runbook": "docs/runbooks/alert-stream-freshness.md",
            "runbook_url": "https://example.invalid/runbook",
        },
    }


def test_message_has_status_class_run_id_and_runbook() -> None:
    text = notify.format_message(_alert(), "firing")

    assert text.startswith("[AKTIF] Consumer lag 5000 pesan (peringatan)")
    assert "kelas: stream-lag" in text
    assert "pemilik: vio" in text
    assert "run_id: run-20261119T1200" in text
    assert "Dampak: Silver dan gold akan terlambat." in text
    assert "Langkah pertama: Cek lag per partisi." in text
    assert "Kode: BmipConsumerLagHigh" in text
    assert "runbook: https://example.invalid/runbook" in text


def test_payload_is_written_and_delivery_recorded(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(notify, "DATA_DIR", tmp_path)
    monkeypatch.setattr(
        notify,
        "send_telegram",
        lambda text: {"ok": False, "skipped": True, "detail": "no token"},
    )

    results = notify.handle_payload(
        {"status": "firing", "alerts": [_alert()]}
    )

    assert len(results) == 1
    assert results[0]["alert"] == "BmipConsumerLagHigh"
    assert results[0]["telegram"]["skipped"] is True

    stored = [
        json.loads(line)
        for line in (tmp_path / "alerts.jsonl").read_text().splitlines()
        if line.strip()
    ]
    assert stored[0]["payload"]["status"] == "firing"

    deliveries = [
        json.loads(line)
        for line in (tmp_path / "deliveries.jsonl").read_text().splitlines()
        if line.strip()
    ]
    assert deliveries[0]["run_id"] == "run-20261119T1200"


def test_resolved_service_alert_uses_indonesian_and_na_run_id() -> None:
    alert = _alert("resolved")
    alert["labels"]["alert_class"] = "service"
    alert["labels"].pop("run_id")
    alert["annotations"]["summary"] = "Query API tidak bisa di-scrape"

    text = notify.format_message(alert, "resolved")

    assert text.startswith("[SELESAI] Query API tidak bisa di-scrape (peringatan)")
    assert "run_id: n/a (alert service)" in text


@pytest.mark.parametrize(
    ("alert_class", "alertname"),
    [
        ("job-failure", "BmipBatchJobStale"),
        ("stream-lag", "BmipConsumerLagHigh"),
        ("service", "BmipApiDown"),
    ],
)
def test_firing_and_resolved_are_recorded_for_each_alert_class(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    alert_class: str,
    alertname: str,
) -> None:
    monkeypatch.setattr(notify, "DATA_DIR", tmp_path)
    monkeypatch.setattr(
        notify,
        "send_telegram",
        lambda text: {"ok": True, "status": 200},
    )

    for status in ("firing", "resolved"):
        alert = _alert(status)
        alert["labels"]["alert_class"] = alert_class
        alert["labels"]["alertname"] = alertname
        results = notify.handle_payload({"status": status, "alerts": [alert]})
        assert results[0]["alert"] == alertname
        assert results[0]["status"] == status
        assert results[0]["telegram"]["ok"] is True

    stored_alerts = [
        json.loads(line)
        for line in (tmp_path / "alerts.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert [row["status"] for row in stored_alerts] == ["firing", "resolved"]

    deliveries = [
        json.loads(line)
        for line in (tmp_path / "deliveries.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert [row["status"] for row in deliveries] == ["firing", "resolved"]
    assert deliveries[0]["message"].startswith("[AKTIF]")
    assert deliveries[1]["message"].startswith("[SELESAI]")
