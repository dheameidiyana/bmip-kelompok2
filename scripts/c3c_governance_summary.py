"""Summarise catalogue metadata, lineage, retention, and DQ evidence.

The output is a tracked Markdown snapshot for BAB IV 4.9, built from files that
already live in the repository: ``catalog/datasets.yml``, the OpenLineage spool,
the latest DQ report, and the DQ fault evidence.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATALOG = ROOT / "catalog" / "datasets.yml"
DEFAULT_SPOOL = ROOT / "evidence" / "lineage" / "spool"
DEFAULT_DQ = ROOT / "evidence" / "dq"
DEFAULT_OUTPUT = ROOT / "evidence" / "catalog"

REQUIRED_FIELDS = (
    "id",
    "name",
    "layer",
    "domain",
    "kind",
    "location",
    "description",
    "owner",
    "classification",
    "retention_days",
)
LAYER_RETENTION = {"bronze": 14, "silver": 30, "gold": 90}


def _stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def _lineage_edges(spool_dir: Path) -> tuple[int, Counter[str], set[tuple[str, str, str]]]:
    events = 0
    jobs: Counter[str] = Counter()
    edges: set[tuple[str, str, str]] = set()
    for path in sorted(spool_dir.glob("events_*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            event = json.loads(line)
            events += 1
            job = str((event.get("job") or {}).get("name") or "-")
            jobs[job] += 1
            if event.get("eventType") != "COMPLETE":
                continue
            inputs = [str(item.get("name") or "-") for item in event.get("inputs") or []]
            outputs = [str(item.get("name") or "-") for item in event.get("outputs") or []]
            for source in inputs:
                for target in outputs:
                    edges.add((job, source, target))
    return events, jobs, edges


def _latest_dq(dq_dir: Path) -> tuple[Path | None, dict[str, Any] | None]:
    reports = sorted(dq_dir.glob("dq_report_*.json"))
    if not reports:
        return None, None
    path = reports[-1]
    return path, json.loads(path.read_text(encoding="utf-8"))


def _quarantine_evidence() -> dict[str, Any] | None:
    paths = sorted((ROOT / "evidence" / "faults").glob("C3D_dq_*.json"))
    if not paths:
        return None
    payload = json.loads(paths[-1].read_text(encoding="utf-8"))
    return {
        "file": str(paths[-1].relative_to(ROOT)),
        "status": payload.get("status"),
        "detail": payload.get("detail") or {},
    }


def build_summary(catalog_path: Path, spool_dir: Path, dq_dir: Path) -> str:
    payload = yaml.safe_load(catalog_path.read_text(encoding="utf-8")) or {}
    datasets = payload.get("datasets") or []
    owners = Counter(str(item.get("owner")) for item in datasets)
    classes = Counter(str(item.get("classification")) for item in datasets)
    layers = Counter(str(item.get("layer")) for item in datasets)
    missing = {
        field: sum(1 for item in datasets if item.get(field) in (None, ""))
        for field in REQUIRED_FIELDS
    }
    retention_violations = [
        f"{item.get('id')}: {item.get('retention_days')} != {LAYER_RETENTION[item.get('layer')]}"
        for item in datasets
        if item.get("layer") in LAYER_RETENTION
        and int(item.get("retention_days") or 0) != LAYER_RETENTION[str(item.get("layer"))]
    ]

    lines = [
        "# Ringkasan Evidence Governance (BAB IV 4.9)",
        "",
        f"- Dibuat: {datetime.now(UTC).isoformat(timespec='seconds')}",
        f"- Sumber metadata: `{catalog_path.relative_to(ROOT).as_posix()}`",
        f"- Jumlah dataset: {len(datasets)}",
        "",
        "## Metadata dan ownership",
        "",
        "| Pemeriksaan | Hasil |",
        "| --- | --- |",
        f"| Dataset tanpa field wajib | {sum(missing.values())} |",
        f"| Pelanggaran retensi layer (bronze 14 / silver 30 / gold 90) | "
        f"{len(retention_violations)} |",
        "| Owner | "
        + ", ".join(f"`{name}`={count}" for name, count in sorted(owners.items()))
        + " |",
        "| Klasifikasi | "
        + ", ".join(f"`{name}`={count}" for name, count in sorted(classes.items()))
        + " |",
        "| Layer | "
        + ", ".join(f"`{name}`={count}" for name, count in sorted(layers.items()))
        + " |",
        "",
        "Field wajib yang diperiksa: " + ", ".join(f"`{field}`" for field in REQUIRED_FIELDS) + ".",
        "",
    ]
    if retention_violations:
        lines.append("Pelanggaran retensi: " + "; ".join(retention_violations))
        lines.append("")

    events, jobs, edges = _lineage_edges(spool_dir)
    job_text = ", ".join(f"`{name}` ({count})" for name, count in sorted(jobs.items())) or "-"
    lines.extend(
        [
            "## Lineage",
            "",
            f"- Event di spool `{spool_dir.relative_to(ROOT).as_posix()}`: {events}",
            f"- Job yang tercatat: {job_text}",
            "- Rantai yang diimplementasikan: `bronze -> silver` oleh flow `transform-silver` "
            "(`src/bmip/flows/ingestion.py`) dan `market-stream` (`src/bmip/transform/cli.py`); "
            "`silver -> gold` oleh `dbt_build`; `gold -> serving` oleh `publish-serving`.",
            f"- Edge unik dari spool: {len(edges)}",
            "",
            "| Job | Input | Output |",
            "| --- | --- | --- |",
        ]
    )
    for job, source, target in sorted(edges)[:40]:
        lines.append(f"| `{job}` | `{source}` | `{target}` |")
    if len(edges) > 40:
        lines.append(f"| ... | ... | ({len(edges) - 40} edge lain) |")
    lines.append("")

    dq_path, dq_report = _latest_dq(dq_dir)
    lines.extend(["## Kualitas data dan quarantine", ""])
    if dq_report and dq_path is not None:
        suites = dq_report.get("suites") or []
        lines.extend(
            [
                f"- Laporan terbaru: `{dq_path.relative_to(ROOT).as_posix()}` "
                f"(generated_at `{dq_report.get('generated_at')}`)",
                f"- Status: `{dq_report.get('status')}`; suite: {len(suites)}; "
                f"critical: {len(dq_report.get('critical_failures') or [])}; "
                f"warning: {len(dq_report.get('warning_failures') or [])}",
                "",
                "| Suite | Rows | Critical | Warning |",
                "| --- | --- | --- | --- |",
            ]
        )
        for suite in suites:
            name = suite.get("suite") or suite.get("name") or "-"
            lines.append(
                f"| `{name}` | {suite.get('rows')} | "
                f"{len(suite.get('critical_failures') or [])} | "
                f"{len(suite.get('warning_failures') or [])} |"
            )
    else:
        lines.append("- Belum ada `evidence/dq/dq_report_*.json`.")
    quarantine = _quarantine_evidence()
    lines.append("")
    if quarantine:
        detail = quarantine["detail"]
        lines.extend(
            [
                f"- Bukti fault DQ: `{quarantine['file']}` status `{quarantine['status']}`; "
                f"gate_blocked=`{detail.get('gate_blocked')}`; "
                f"quarantine_action=`{detail.get('quarantine_action')}`.",
                "- Bucket/namespace `quarantine` disiapkan di `deploy/lakekeeper/bootstrap.py`; "
                "jalur karantina stream dan batch ada di `src/bmip/transform/stream.py` dan "
                "`src/bmip/transform/silver.py`.",
            ]
        )
    else:
        lines.append("- Belum ada bukti fault DQ `evidence/faults/C3D_dq_*.json`.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--spool-dir", type=Path, default=DEFAULT_SPOOL)
    parser.add_argument("--dq-dir", type=Path, default=DEFAULT_DQ)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    output = args.output_dir / f"governance-summary_{_stamp()}.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        build_summary(args.catalog, args.spool_dir, args.dq_dir),
        encoding="utf-8",
    )
    print(output.relative_to(ROOT).as_posix() if output.is_relative_to(ROOT) else output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
