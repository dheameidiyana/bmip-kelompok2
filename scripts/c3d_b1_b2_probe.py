#!/usr/bin/env python3
"""B1/B2 storage probes for the T-42 close-out.

B1 creates a partitioned probe table with many small files in one partition,
runs the lifecycle compaction rewrite, and records files/rows before and after.
B2 creates a multi-partition probe table and compares a full scan with a
partition-pruned scan on a dataset that is large enough for the timing to be
meaningful. Both results are written as evidence, not typed by hand.
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import time
import uuid
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow as pa
from pyiceberg.exceptions import NoSuchTableError
from pyiceberg.expressions import EqualTo
from pyiceberg.partitioning import PartitionField, PartitionSpec
from pyiceberg.schema import Schema
from pyiceberg.transforms import IdentityTransform
from pyiceberg.types import DateType, DoubleType, LongType, NestedField

from bmip.common.config import get_settings
from bmip.lifecycle import TARGET_FILE_BYTES, compact_table
from bmip.transform.iceberg import (
    ensure_namespace,
    load_rest_catalog,
    table_with_host_io,
)

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "benchmark"
PROBE_NAMESPACE = "silver"


def _iso(value: datetime | None = None) -> str:
    return (value or datetime.now(UTC)).isoformat(timespec="seconds").replace("+00:00", "Z")


def _commit() -> str:
    return subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()


def _write(name: str, payload: dict[str, Any]) -> Path:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    path = EVIDENCE / name
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    return path


def _drop(catalog, identifier: str) -> None:
    try:
        catalog.drop_table(identifier)
    except NoSuchTableError:
        return


def _partitioned_schema(*extra: tuple[int, str, object]) -> Schema:
    fields = [
        NestedField(1, "id", LongType(), required=True),
        NestedField(2, "event_date", DateType(), required=True),
    ]
    fields.extend(
        NestedField(field_id, name, kind, required=False)
        for field_id, name, kind in extra
    )
    return Schema(*fields)


def _partition_spec() -> PartitionSpec:
    return PartitionSpec(
        PartitionField(source_id=2, field_id=1000, transform=IdentityTransform(), name="event_date")
    )


def _probe_location(name: str) -> str:
    return f"s3://lakehouse/warehouse/silver.db/{name}_{uuid.uuid4().hex[:8]}"


def run_b1(catalog, settings, stamp: str) -> dict[str, Any]:
    identifier = "silver.c3d_b1_probe"
    _drop(catalog, identifier)
    ensure_namespace(catalog, PROBE_NAMESPACE)
    created = catalog.create_table(
        identifier,
        schema=_partitioned_schema(),
        partition_spec=_partition_spec(),
        location=_probe_location("c3d_b1_probe"),
    )
    table = table_with_host_io(catalog, settings, identifier, "process")
    today = date.today()
    for index in range(12):
        payload = pa.Table.from_arrays(
            [
                pa.array([index], type=pa.int64()),
                pa.array([today], type=pa.date32()),
            ],
            schema=pa.schema(
                [
                    pa.field("id", pa.int64(), nullable=False),
                    pa.field("event_date", pa.date32(), nullable=False),
                ]
            ),
        )
        table.append(payload)

    before_rows = table.scan().to_arrow().num_rows
    started = time.perf_counter()
    report = compact_table(table)
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    after_rows = table.scan().to_arrow().num_rows
    payload = {
        "id": "T-42-B1",
        "timestamp": _iso(),
        "commit": _commit(),
        "command": "python scripts/c3d_b1_b2_probe.py --steps b1",
        "result": (
            "PASS"
            if report["candidates"] > 0 and report["rewritten"] and after_rows == before_rows
            else "FAIL"
        ),
        "owner": "anin",
        "table": identifier,
        "table_location": created.location(),
        "target_file_bytes": TARGET_FILE_BYTES,
        "probe_rows_per_file": 1,
        "rows_before": before_rows,
        "rows_after": after_rows,
        "elapsed_ms": round(elapsed_ms, 3),
        "candidates": report["candidates"],
        "rewritten": report["rewritten"],
        "skipped": report["skipped"],
        "files_before": report["before"]["files"],
        "files_after": report["after"]["files"],
        "bytes_before": report["before"]["bytes"],
        "bytes_after": report["after"]["bytes"],
        "note": (
            "Probe files are deliberately tiny to force multiple files per partition; "
            "this proves the rewrite path, not the 128 MB target-file size."
        ),
    }
    path = _write(f"b1-compaction-probe_{stamp}.json", payload)
    _drop(catalog, identifier)
    payload["evidence"] = str(path.relative_to(ROOT))
    return payload


def run_b2(catalog, settings, stamp: str) -> dict[str, Any]:
    identifier = "silver.c3d_b2_probe"
    _drop(catalog, identifier)
    ensure_namespace(catalog, PROBE_NAMESPACE)
    created = catalog.create_table(
        identifier,
        schema=_partitioned_schema((3, "value", DoubleType())),
        partition_spec=_partition_spec(),
        location=_probe_location("c3d_b2_probe"),
    )
    table = table_with_host_io(catalog, settings, identifier, "process")
    first = date.today() - timedelta(days=9)
    rows_per_date = 5_000
    dates = [first + timedelta(days=offset) for offset in range(10)]
    for event_date in dates:
        payload = pa.Table.from_arrays(
            [
                pa.array(range(rows_per_date), type=pa.int64()),
                pa.array([event_date] * rows_per_date, type=pa.date32()),
                pa.array(
                    [float(index) / rows_per_date for index in range(rows_per_date)],
                    type=pa.float64(),
                ),
            ],
            schema=pa.schema(
                [
                    pa.field("id", pa.int64(), nullable=False),
                    pa.field("event_date", pa.date32(), nullable=False),
                    pa.field("value", pa.float64(), nullable=True),
                ]
            ),
        )
        table.append(payload)

    latest = max(dates)
    full_runs: list[float] = []
    pruned_runs: list[float] = []
    full_rows = 0
    pruned_rows = 0
    for _ in range(3):
        started = time.perf_counter()
        full = table.scan().to_arrow()
        full_runs.append((time.perf_counter() - started) * 1000.0)
        full_rows = full.num_rows

        started = time.perf_counter()
        pruned = table.scan(row_filter=EqualTo("event_date", latest)).to_arrow()
        pruned_runs.append((time.perf_counter() - started) * 1000.0)
        pruned_rows = pruned.num_rows

    full_ms = statistics.median(full_runs)
    pruned_ms = statistics.median(pruned_runs)
    payload = {
        "id": "T-42-B2",
        "timestamp": _iso(),
        "commit": _commit(),
        "command": "python scripts/c3d_b1_b2_probe.py --steps b2",
        "result": "PASS" if pruned_rows < full_rows and pruned_ms <= full_ms else "FAIL",
        "owner": "anin",
        "table": identifier,
        "table_location": created.location(),
        "partitions": len(dates),
        "rows_per_partition": rows_per_date,
        "full_rows": full_rows,
        "pruned_rows": pruned_rows,
        "full_ms": round(full_ms, 3),
        "pruned_ms": round(pruned_ms, 3),
        "full_runs_ms": [round(value, 3) for value in full_runs],
        "pruned_runs_ms": [round(value, 3) for value in pruned_runs],
        "speedup": round(full_ms / pruned_ms, 2) if pruned_ms else None,
        "note": "10 partitions x 5,000 rows; full scan versus EqualTo(event_date, latest).",
    }
    path = _write(f"b2-partition-probe_{stamp}.json", payload)
    _drop(catalog, identifier)
    payload["evidence"] = str(path.relative_to(ROOT))
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", default="b1,b2", help="comma-separated: b1,b2")
    args = parser.parse_args()
    steps = [item.strip() for item in args.steps.split(",") if item.strip()]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    settings = get_settings()
    catalog = load_rest_catalog(settings, "process")
    results = []
    if "b1" in steps:
        results.append(run_b1(catalog, settings, stamp))
    if "b2" in steps:
        results.append(run_b2(catalog, settings, stamp))
    print(json.dumps(results, indent=2, default=str))
    return 0 if all(item["result"] == "PASS" for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
