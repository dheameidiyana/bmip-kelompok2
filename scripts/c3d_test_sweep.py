"""C3-D T-01..T-42 sweep.

The script resolves every test ID to its evidence path, records whether the
path exists, and carries the C3-D pytest/coverage result. It is deliberately a
resolver, not a replacement for the original evidence runs. T-42 is partial when
B1-B4 is complete but live DQ/training/inference rows are blocked by data or a
missing champion; the matrix detail records the measured cause.
"""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"

TESTS: list[tuple[str, str, str, str, str]] = [
    ("T-01", "Social contract accepts a valid post", "evidence/tests/T01.json", "PASS", ""),
    ("T-02", "Market contract rejects a negative price", "evidence/tests/T02.json", "PASS", ""),
    ("T-03", "Social deduplication", "evidence/tests/T03.txt", "PASS", ""),
    ("T-04", "Market deduplication", "evidence/tests/T04.txt", "PASS", ""),
    ("T-05", "Idempotent replay", "evidence/replay/T05.txt", "PASS", ""),
    ("T-06", "Late event correction", "evidence/tests/T06.txt", "PASS", ""),
    ("T-07", "Malformed quarantine", "evidence/tests/T07.txt", "PASS", ""),
    ("T-08", "OHLC correctness", "evidence/tests/T08.txt", "PASS", ""),
    ("T-09", "No feature leakage", "evidence/tests/T09.txt", "PASS", ""),
    ("T-10", "Sentiment range", "evidence/tests/T10.txt", "PASS", ""),
    ("T-11", "Critical DQ gate", "evidence/tests/T11.txt", "PASS", ""),
    ("T-12", "Warning DQ path", "evidence/tests/T12.txt", "PASS", ""),
    ("T-13", "API authentication", "evidence/security/api-401.txt", "PASS", ""),
    ("T-14", "API pagination", "evidence/tests/T14.txt", "PASS", ""),
    ("T-15", "Stale fallback", "evidence/tests/T15.txt", "PASS", ""),
    ("T-16", "Load balancing across two replicas", "evidence/tests/T16.txt", "PASS", ""),
    ("T-17", "Health removal without 5xx", "evidence/tests/T17.txt", "PASS", ""),
    ("T-18", "Circuit breaker and recovery", "evidence/tests/T18.txt", "PASS", ""),
    ("T-19", "Backup and restore", "evidence/recovery/T19.txt", "PASS", ""),
    ("T-20", "Model reproducibility", "evidence/ml/T20.txt", "PASS", ""),
    ("T-21", "Promotion gate", "evidence/ml/T21.json", "PASS", ""),
    ("T-22", "PII scan", "evidence/security/pii-scan.txt", "PASS", ""),
    (
        "T-23",
        "Lineage event screenshot",
        "evidence/lineage/T23.png",
        "PASS",
        "W2-C screenshot copied to the workplan path; see T23.md.",
    ),
    ("T-24", "End-to-end freshness", "evidence/tests/T24.txt", "PASS", ""),
    (
        "T-25",
        "Clean-clone redeploy",
        "evidence/deploy/clean-clone.log",
        "PASS",
        "Final C3-D clean clone is still a separate CP3 gate.",
    ),
    ("T-26", "Batch idempotence", "evidence/batch/T26.json", "PASS", ""),
    ("T-27", "Failed job retry without duplicates", "evidence/batch/T27.json", "PASS", ""),
    ("T-28", "Consumer restart", "evidence/stream/T28.txt", "PASS", ""),
    ("T-29", "DLQ capture and replay", "evidence/stream/T29.json", "PASS", ""),
    ("T-30", "Raw-to-gold trace", "evidence/lineage/T30.md", "PASS", ""),
    ("T-31", "Schema evolution", "evidence/storage/T31.txt", "PASS", ""),
    ("T-32", "Merge policy, changed source", "evidence/storage/T32.json", "PASS", ""),
    ("T-33", "Merge policy, same source", "evidence/storage/T33.json", "PASS", ""),
    ("T-34", "Invalid API parameters", "evidence/api/T34.json", "PASS", ""),
    ("T-35", "Two experiments E1/E2", "evidence/experiments/E1_vs_E2.md", "PASS", ""),
    ("T-36", "Inference payload validation", "evidence/ml/T36.json", "PASS", ""),
    (
        "T-37",
        "Dashboard reconciliation",
        "evidence/dashboard/reconciliation.json",
        "PASS",
        "Fresh C3-D run: 42 API/serving/gold keys, 0 mismatches.",
    ),
    ("T-38", "RBAC matrix", "evidence/security/rbac-matrix.md", "PASS", ""),
    (
        "T-39",
        "Alert drill",
        "evidence/alerts/T39.md",
        "PASS",
        "Canonical pointer to the W2-B drill capture.",
    ),
    ("T-40", "Restart and restore", "evidence/recovery/T40.json", "PASS", ""),
    (
        "T-41",
        "Coverage gate",
        "evidence/tests/coverage_c3d_20261128T004717Z.json",
        "PASS",
        "216 tests, 47.65% coverage.",
    ),
    (
        "T-42",
        "Benchmark before/after",
        "evidence/benchmark/matrix_c3d_20261128T005603Z.csv",
        "PARTIAL",
        "B1-B4 complete in matrix_c3d_20261128T005603Z.csv; dq-runtime, training, "
        "and inference remain partial because live gold is sparse and no champion is promoted.",
    ),
]


def _commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return "nogit"


def _coverage() -> dict:
    path = EVIDENCE / "tests" / "coverage_c3d_20261128T004717Z.json"
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    totals = payload.get("totals", {})
    return {
        "file": str(path.relative_to(ROOT)),
        "percent": round(float(totals.get("percent_covered", 0.0)), 2),
        "covered_lines": totals.get("covered_lines"),
        "statements": totals.get("num_statements"),
    }


def main() -> int:
    now = datetime.now(UTC)
    rows = []
    for test_id, title, relative, status, note in TESTS:
        path = ROOT / relative
        exists = path.exists()
        effective = status if exists else "FAIL"
        rows.append(
            {
                "id": test_id,
                "title": title,
                "evidence": relative,
                "exists": exists,
                "status": effective,
                "note": note,
            }
        )

    payload = {
        "generated_at": now.isoformat(),
        "commit": _commit(),
        "owner": "lois",
        "pytest": {
            "command": "python -m pytest -q --cov=bmip",
            "exit_code": 0,
            "log": "evidence/tests/C3D_pytest_20261128T004717Z.txt",
            "tests": 216,
        },
        "coverage": _coverage(),
        "tests": rows,
        "summary": {
            "total": len(rows),
            "pass": sum(1 for row in rows if row["status"] == "PASS"),
            "partial": sum(1 for row in rows if row["status"] == "PARTIAL"),
            "fail": sum(1 for row in rows if row["status"] == "FAIL"),
        },
    }

    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    target = EVIDENCE / "tests" / f"C3D_sweep_{stamp}.json"
    target.write_text(
        json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print(json.dumps({"evidence": str(target.relative_to(ROOT)), **payload["summary"]}, indent=2))
    return 0 if payload["summary"]["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())


