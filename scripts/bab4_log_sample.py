#!/usr/bin/env python3
"""Emit a reproducible sample of the BMIP structured log contract.

The sample is produced offline: it does not need Docker, Loki, or Promtail.
It shows the six shared fields plus ``request_id``/``run_id`` correlation and
writes a short diagnosis that a reader can follow from a log line to a cause.
"""

from __future__ import annotations

import io
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bmip.common.logging import JsonFormatter, set_run_id, set_service

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "evidence" / "observability"


def _stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def _capture(
    service: str,
    run_id: str,
    events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger(f"bab4.sample.{service}")
    logger.handlers.clear()
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    set_service(service)
    set_run_id(run_id)
    for event in events:
        extra = dict(event.get("extra") or {})
        exception = event.get("exception")
        if exception is not None:
            extra["ctx_exception"] = f"{type(exception).__name__}: {exception}"
        logger.log(event["level"], event["message"], extra=extra)
    handler.flush()
    return [json.loads(line) for line in stream.getvalue().splitlines() if line.strip()]


def build_sample() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    rows.extend(
        _capture(
            "api",
            "api-demo-20261222",
            [
                {
                    "level": logging.INFO,
                    "message": "http_request",
                    "extra": {
                        "ctx_request_id": "req-demo-7f3a",
                        "ctx_method": "GET",
                        "ctx_path": "/v1/market/latest",
                        "ctx_status": 200,
                        "ctx_duration_ms": 12.4,
                        "ctx_instance": "api-1",
                    },
                },
                {
                    "level": logging.ERROR,
                    "message": "unhandled api error",
                    "exception": ValueError("lake reader unavailable"),
                    "extra": {
                        "ctx_request_id": "req-demo-7f3a",
                        "ctx_path": "/v1/market/ohlc",
                    },
                },
            ],
        )
    )
    rows.extend(
        _capture(
            "gold",
            "gold-demo-20261222T041500Z",
            [
                {
                    "level": logging.ERROR,
                    "message": "gold build failed",
                    "exception": RuntimeError("silver quality gate: critical failure"),
                    "extra": {"ctx_job": "gold", "ctx_layer": "silver"},
                }
            ],
        )
    )
    rows.extend(
        _capture(
            "stream-processor",
            "stream-demo-20261222T041600Z",
            [
                {
                    "level": logging.WARNING,
                    "message": "market event rejected",
                    "extra": {"ctx_reason": "negative price", "ctx_offset": 42},
                }
            ],
        )
    )
    return rows


def diagnosis_markdown(rows: list[dict[str, Any]], stamp: str) -> str:
    request_ids = sorted({row["request_id"] for row in rows if row.get("request_id")})
    run_ids = sorted({row["run_id"] for row in rows if row.get("run_id")})
    return "\n".join(
        [
            "# Sample Structured Log and Diagnosis",
            "",
            f"- Generated: `{stamp}`",
            f"- Request IDs: {', '.join(f'`{value}`' for value in request_ids)}",
            f"- Run IDs: {', '.join(f'`{value}`' for value in run_ids)}",
            "",
            "## Trace one request",
            "",
            "1. Client sends `X-Request-ID: req-demo-7f3a` to `GET /v1/market/latest`.",
            "2. The API emits `http_request` with status `200`, duration `12.4` ms,"
            " and the same `request_id`.",
            "3. The error path emits `unhandled api error` with the same `request_id`"
            " and the exception `ValueError: lake reader unavailable`.",
            "4. An operator can filter Loki with `{service=\"api\"} |= \"req-demo-7f3a\"`"
            " and follow the request from response header to log line.",
            "",
            "## Trace one batch run",
            "",
            "1. The gold job runs under `run_id=gold-demo-20261222T041500Z`.",
            "2. Its failure line carries the same `run_id` and the exception"
            " `RuntimeError: silver quality gate: critical failure`.",
            "3. The batch metrics pushed by `batch_run()` carry the same `run_id` label,"
            " so a dashboard/alert can quote the failing run.",
            "",
            "## Contract fields",
            "",
            "Every line has `timestamp`, `severity`, `service`, `logger`, and `message`;"
            " lines that belong to a job or request also have `run_id` and/or `request_id`.",
            "Errors include an `exception` field with the error type and message.",
            "",
        ]
    )


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = _stamp()
    rows = build_sample()
    jsonl_path = OUTPUT_DIR / f"log-sample_{stamp}.jsonl"
    jsonl_path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    markdown_path = OUTPUT_DIR / f"log-diagnosis_{stamp}.md"
    markdown_path.write_text(diagnosis_markdown(rows, stamp), encoding="utf-8")
    print(json.dumps({"jsonl": str(jsonl_path), "diagnosis": str(markdown_path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
