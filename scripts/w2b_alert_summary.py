"""Summarise the local Alertmanager webhook logs into tracked evidence.

The raw ``alerts.jsonl`` and ``deliveries.jsonl`` files under
``evidence/alerts/`` are intentionally ignored by Git because Alertmanager keeps
appending to them. This script reads the local files and writes a small,
reviewable Markdown summary that can be committed with the report.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / "evidence" / "alerts"


def _stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _alert_entries(alerts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for row in alerts:
        status = str(row.get("status") or "firing")
        for alert in (row.get("payload") or {}).get("alerts") or []:
            labels = alert.get("labels") or {}
            entries.append(
                {
                    "alert_class": str(labels.get("alert_class") or "unknown"),
                    "alertname": str(labels.get("alertname") or "unknown"),
                    "status": str(alert.get("status") or status),
                    "severity": str(labels.get("severity") or "-"),
                    "received_at": str(row.get("received_at") or ""),
                    "run_id": labels.get("run_id"),
                }
            )
    return entries


def _first(entries: list[dict[str, Any]], **match: str) -> dict[str, Any] | None:
    for entry in sorted(entries, key=lambda item: item["received_at"]):
        if all(entry.get(key) == value for key, value in match.items()):
            return entry
    return None


def build_summary(alerts: list[dict[str, Any]], deliveries: list[dict[str, Any]]) -> str:
    entries = _alert_entries(alerts)
    classes = sorted({entry["alert_class"] for entry in entries})
    alert_class = {entry["alertname"]: entry["alert_class"] for entry in entries}

    lines = [
        "# Ringkasan Evidence Alerting (BAB IV 4.7)",
        "",
        f"- Dibuat: {datetime.now(UTC).isoformat(timespec='seconds')}",
        f"- Payload webhook: {len(alerts)} baris di `alerts.jsonl`",
        f"- Delivery tercatat: {len(deliveries)} baris di `deliveries.jsonl`",
        f"- Entri alert: {len(entries)}",
        "- Catatan: file JSONL asli di-gitignore; ringkasan ini yang di-commit.",
        "",
        "## Ringkasan per kelas alert",
        "",
        "| Kelas | Alert unik | Entri firing | Entri resolved | "
        "Contoh firing pertama | Contoh resolved pertama |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for alert_class_name in classes:
        class_entries = [entry for entry in entries if entry["alert_class"] == alert_class_name]
        names = sorted({entry["alertname"] for entry in class_entries})
        firing = [entry for entry in class_entries if entry["status"] == "firing"]
        resolved = [entry for entry in class_entries if entry["status"] == "resolved"]
        first_firing = _first(class_entries, status="firing")
        first_resolved = _first(class_entries, status="resolved")
        firing_text = (
            f"`{first_firing['alertname']}` @ {first_firing['received_at']}"
            if first_firing
            else "-"
        )
        resolved_text = (
            f"`{first_resolved['alertname']}` @ {first_resolved['received_at']}"
            if first_resolved
            else "tidak tercatat"
        )
        lines.append(
            f"| `{alert_class_name}` | {', '.join(f'`{name}`' for name in names)} | "
            f"{len(firing)} | {len(resolved)} | {firing_text} | {resolved_text} |"
        )

    lines.extend(
        [
            "",
            "## Rincian per alert",
            "",
            "| Alert | Kelas | Severity | Firing | Resolved |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in entries:
        grouped[entry["alertname"]].append(entry)
    for name in sorted(grouped):
        rows = grouped[name]
        firing = sum(1 for row in rows if row["status"] == "firing")
        resolved = sum(1 for row in rows if row["status"] == "resolved")
        lines.append(
            f"| `{name}` | `{rows[0]['alert_class']}` | {rows[0]['severity']} | "
            f"{firing} | {resolved} |"
        )

    delivery_counts = Counter(
        (
            alert_class.get(str(row.get("alert")), "unknown"),
            str(row.get("status") or "unknown"),
            "ok" if (row.get("telegram") or {}).get("ok") else "not_sent",
        )
        for row in deliveries
    )
    lines.extend(
        [
            "",
            "## Delivery ke channel",
            "",
            "| Kelas | Status alert | Hasil Telegram | Jumlah |",
            "| --- | --- | --- | --- |",
        ]
    )
    for (class_name, status, result), count in sorted(delivery_counts.items()):
        lines.append(f"| `{class_name}` | {status} | {result} | {count} |")

    skipped = sum(
        1 for row in deliveries if (row.get("telegram") or {}).get("skipped") is True
    )
    lines.extend(
        [
            "",
            "## Keterbatasan yang tercatat",
            "",
            f"- Delivery dengan `telegram.skipped=true`: {skipped} dari {len(deliveries)}. "
            "Saat capture token Telegram belum diisi, sehingga penerimaan tercatat di "
            "webhook `/alert` dan `deliveries.jsonl`, bukan sebagai pesan Telegram.",
            "- Notifikasi resolve (`send_resolved: true` di `alertmanager.yml`) tervalidasi "
            "lewat payload resolved yang tercatat dan unit test `test_notify.py`.",
        ]
    )
    for class_name in classes:
        class_entries = [entry for entry in entries if entry["alert_class"] == class_name]
        if not any(entry["status"] == "resolved" for entry in class_entries):
            lines.append(
                f"- Kelas `{class_name}` belum memiliki baris `resolved` di log lokal; "
                "ditutup di laporan sebagai keterbatasan/ drill lanjutan."
            )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--alerts-dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)

    alerts = _load_jsonl(args.alerts_dir / "alerts.jsonl")
    deliveries = _load_jsonl(args.alerts_dir / "deliveries.jsonl")
    output = args.output or args.alerts_dir / f"summary_{_stamp()}.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_summary(alerts, deliveries), encoding="utf-8")
    print(output.relative_to(ROOT).as_posix() if output.is_relative_to(ROOT) else output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
