"""C3-D data-quality injection matrix (DQ-01..DQ-08).

The script builds a deterministic, clean fixture for every suite, mutates one
dataset per case, runs the real checkpoint runner, and writes the machine
readable evidence under ``evidence/dq``. It never overwrites the W1-D
``dq_report.json``; every artefact carries a UTC timestamp.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

os.environ.setdefault("TQDM_DISABLE", "1")

import pandas as pd

from bmip.quality.checkpoint import suites_for
from bmip.quality.runner import QualityGateError, run_checkpoint

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "evidence" / "dq"
OWNER = "lois"
START = "2026-11-27T00:00:00Z"


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _stamp(now: datetime) -> str:
    return now.strftime("%Y%m%dT%H%M%SZ")


def _commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            text=True,
        ).strip()
    except Exception:
        return "nogit"


def _hours(count: int) -> pd.DatetimeIndex:
    return pd.date_range(START, periods=count, freq="h", tz="UTC")


def _minutes(count: int) -> pd.DatetimeIndex:
    return pd.date_range(START, periods=count, freq="min", tz="UTC")


def _clean_frames() -> dict[str, pd.DataFrame]:
    hours = _hours(3)
    minutes = _minutes(180)

    gold_market = pd.DataFrame(
        {
            "symbol": ["BTCUSDT"] * 3,
            "window_start": hours,
            "open": [100.0, 101.0, 102.0],
            "high": [101.0, 102.0, 103.0],
            "low": [99.0, 100.0, 101.0],
            "close": [100.5, 101.5, 102.5],
            "volume": [10.0, 11.0, 12.0],
            "trade_count": [100, 110, 120],
        }
    )

    silver_market = pd.DataFrame(
        {
            "symbol": ["BTCUSDT"] * len(minutes),
            "window_start": minutes,
            "open": [100.0] * len(minutes),
            "high": [101.0] * len(minutes),
            "low": [99.0] * len(minutes),
            "close": [100.5] * len(minutes),
            "volume": [1.0] * len(minutes),
            "trade_count": [1] * len(minutes),
        }
    )

    trades = pd.DataFrame(
        {
            "symbol": ["BTCUSDT"] * 50,
            "trade_id": [f"trade-{index:04d}" for index in range(50)],
        }
    )

    social_post = pd.DataFrame(
        {
            "post_key": ["post-a", "post-b", "post-c"],
            "text": ["hello", "world", "third"],
            "author_key": ["author-1", "author-2", "author-3"],
        }
    )

    social_sentiment = pd.DataFrame(
        {
            "post_key": ["post-a", "post-b", "post-c"],
            "sentiment_score": [0.5, -0.2, 0.0],
            "sentiment_model_version": ["vader-3.3.2"] * 3,
        }
    )

    mart_ml = pd.DataFrame(
        {
            "window_start": hours,
            "feature_snapshot_id": ["snap-1", "snap-2", "snap-3"],
            "dq_status": ["pass", "pass", "pass"],
            "label_start": hours,
            "label_end": hours + pd.Timedelta(hours=1),
            "label_rv_next_1h": [0.01, 0.02, 0.03],
        }
    )

    mart_sentiment = pd.DataFrame(
        {
            "window_start": hours,
            "post_count": [10, 20, 30],
            "mean_sentiment": [0.1, 0.2, -0.1],
        }
    )

    return {
        "silver.market_ohlcv_1m": silver_market,
        "silver.market_trades": trades,
        "silver.social_post": social_post,
        "silver.social_sentiment": social_sentiment,
        "gold.mart_market": gold_market,
        "gold.mart_ml": mart_ml,
        "gold.mart_sentiment": mart_sentiment,
    }


def _copy_frames() -> dict[str, pd.DataFrame]:
    return {name: frame.copy(deep=True) for name, frame in _clean_frames().items()}


def _mutate_dq01(frames: dict[str, pd.DataFrame]) -> None:
    frames["silver.market_trades"].loc[0, "trade_id"] = None


def _mutate_dq02(frames: dict[str, pd.DataFrame]) -> None:
    market = frames["gold.mart_market"]
    frames["gold.mart_market"] = pd.concat(
        [market, market.iloc[[0]]], ignore_index=True
    )


def _mutate_dq03(frames: dict[str, pd.DataFrame]) -> None:
    frames["gold.mart_market"].loc[0, "low"] = 105.0


def _mutate_dq04(frames: dict[str, pd.DataFrame]) -> None:
    frames["silver.social_post"]["author_handle"] = [
        "alice",
        "bob",
        "carol",
    ]


def _mutate_dq05(frames: dict[str, pd.DataFrame]) -> None:
    frames["gold.mart_ml"].loc[1, "label_start"] = (
        frames["gold.mart_ml"].loc[1, "window_start"] + pd.Timedelta(minutes=30)
    )


def _mutate_dq06(frames: dict[str, pd.DataFrame]) -> None:
    frames["gold.mart_market"] = frames["gold.mart_market"].drop(index=1).reset_index(
        drop=True
    )


def _mutate_dq07(frames: dict[str, pd.DataFrame]) -> None:
    reference = frames["silver.market_ohlcv_1m"]
    extra = reference.iloc[[-1]].copy()
    extra.loc[:, "window_start"] = pd.Timestamp("2026-11-27T04:00:00Z")
    frames["silver.market_ohlcv_1m"] = pd.concat(
        [reference, extra], ignore_index=True
    )


def _mutate_dq08(frames: dict[str, pd.DataFrame]) -> None:
    trades = frames["silver.market_trades"]
    duplicates = trades.iloc[[0, 1, 2]].copy()
    frames["silver.market_trades"] = pd.concat(
        [trades, duplicates], ignore_index=True
    )


Case = dict[str, Any]

CASES: list[Case] = [
    {
        "id": "DQ-01",
        "title": "Null trade_id blocks promotion",
        "suite": "silver_market_trades",
        "dataset": "silver.market_trades",
        "rule": "market-trade-id-present",
        "severity": "critical",
        "expected": "fail",
        "gate_blocked": True,
        "mutation": "Set the first silver.market_trades.trade_id to null.",
        "quarantine_action": "quarantine",
        "mutate": _mutate_dq01,
    },
    {
        "id": "DQ-02",
        "title": "Duplicate gold hourly business key",
        "suite": "gold_market",
        "dataset": "gold.mart_market",
        "rule": "gold-market-hour-unique",
        "severity": "critical",
        "expected": "fail",
        "gate_blocked": True,
        "mutation": "Duplicate the first gold.mart_market row.",
        "quarantine_action": "deduplicate",
        "mutate": _mutate_dq02,
    },
    {
        "id": "DQ-03",
        "title": "Impossible OHLC bounds",
        "suite": "gold_market",
        "dataset": "gold.mart_market",
        "rule": "gold-market-ohlc-bounds",
        "severity": "critical",
        "expected": "fail",
        "gate_blocked": True,
        "mutation": "Raise the first gold.mart_market low above its open.",
        "quarantine_action": "quarantine",
        "mutate": _mutate_dq03,
    },
    {
        "id": "DQ-04",
        "title": "Raw PII column in silver social",
        "suite": "silver_social_post",
        "dataset": "silver.social_post",
        "rule": "social-no-raw-pii",
        "severity": "critical",
        "expected": "fail",
        "gate_blocked": True,
        "mutation": "Add the forbidden author_handle column to silver.social_post.",
        "quarantine_action": "block_batch",
        "mutate": _mutate_dq04,
    },
    {
        "id": "DQ-05",
        "title": "Label leakage in mart_ml",
        "suite": "gold_ml",
        "dataset": "gold.mart_ml",
        "rule": "gold-ml-no-leakage",
        "severity": "critical",
        "expected": "fail",
        "gate_blocked": True,
        "mutation": "Shift one label_start 30 minutes after window_start.",
        "quarantine_action": "quarantine",
        "mutate": _mutate_dq05,
    },
    {
        "id": "DQ-06",
        "title": "Missing hourly gold bar",
        "suite": "gold_market",
        "dataset": "gold.mart_market",
        "rule": "gold-market-hourly-gap",
        "severity": "critical",
        "expected": "fail",
        "gate_blocked": True,
        "mutation": "Drop the middle hourly gold.mart_market row.",
        "quarantine_action": "gap_fill",
        "mutate": _mutate_dq06,
    },
    {
        "id": "DQ-07",
        "title": "Gold trails silver by more than 90 minutes",
        "suite": "gold_market",
        "dataset": "gold.mart_market",
        "rule": "gold-market-lag",
        "severity": "critical",
        "expected": "fail",
        "gate_blocked": True,
        "mutation": "Advance the silver reference to 04:00 UTC.",
        "quarantine_action": "backfill",
        "mutate": _mutate_dq07,
    },
    {
        "id": "DQ-08",
        "title": "Duplicate trade rate warning continues",
        "suite": "silver_market_trades",
        "dataset": "silver.market_trades",
        "rule": "market-trade-duplicate-rate",
        "severity": "warning",
        "expected": "fail",
        "gate_blocked": False,
        "mutation": "Append three duplicate trades (5.7% duplicate rate).",
        "quarantine_action": "deduplicate",
        "mutate": _mutate_dq08,
    },
]


def _suite(name: str):
    for suite in suites_for("all"):
        if suite.name == name:
            return suite
    raise KeyError(f"suite not found: {name}")


def _case_datasets(
    suite_name: str, frames: dict[str, pd.DataFrame]
) -> dict[str, pd.DataFrame]:
    suite = _suite(suite_name)
    selected = {suite.dataset: frames[suite.dataset]}
    if suite.dataset == "gold.mart_market":
        selected["silver.market_ohlcv_1m"] = frames["silver.market_ohlcv_1m"]
    return selected


def _payload_hash(row: dict[str, Any]) -> str:
    payload = json.dumps(row, default=str, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _quarantine_records(
    case: Case,
    frames: dict[str, pd.DataFrame],
    now: datetime,
) -> list[dict[str, Any]]:
    if case["quarantine_action"] != "quarantine":
        return []
    frame = frames[case["dataset"]]
    records: list[dict[str, Any]] = []
    if case["id"] == "DQ-01":
        bad = frame[frame["trade_id"].isna()]
        for row in bad.to_dict(orient="records"):
            digest = _payload_hash(row)
            records.append(
                {
                    "case": case["id"],
                    "reason": "schema_violation",
                    "source": case["dataset"],
                    "event_ts": None,
                    "ingest_ts": now.isoformat(),
                    "payload_hash": digest,
                    "raw_ref": (
                        f"quarantine/market/reason=schema/{case['id']}/{digest}.json"
                    ),
                }
            )
    elif case["id"] == "DQ-03":
        bad = frame[
            ~(
                (frame["low"] <= frame["open"])
                & (frame["open"] <= frame["high"])
                & (frame["low"] <= frame["close"])
                & (frame["close"] <= frame["high"])
                & (frame["volume"] >= 0)
                & (frame["trade_count"] > 0)
            )
        ]
        for row in bad.to_dict(orient="records"):
            digest = _payload_hash(row)
            records.append(
                {
                    "case": case["id"],
                    "reason": "ohlc",
                    "source": case["dataset"],
                    "event_ts": str(row.get("window_start")),
                    "ingest_ts": now.isoformat(),
                    "payload_hash": digest,
                    "raw_ref": (
                        f"quarantine/market/reason=ohlc/{case['id']}/{digest}.json"
                    ),
                }
            )
    elif case["id"] == "DQ-05":
        bad = frame[frame["label_start"] != frame["window_start"]]
        for row in bad.to_dict(orient="records"):
            digest = _payload_hash(row)
            records.append(
                {
                    "case": case["id"],
                    "reason": "label_leakage",
                    "source": case["dataset"],
                    "event_ts": str(row.get("window_start")),
                    "ingest_ts": now.isoformat(),
                    "payload_hash": digest,
                    "raw_ref": (
                        f"quarantine/ml/reason=label_leakage/{case['id']}/{digest}.json"
                    ),
                }
            )
    return records


def _run_case(
    case: Case,
    *,
    commit: str,
    owner: str,
    now: datetime,
) -> dict[str, Any]:
    frames = _copy_frames()
    mutate: Callable[[dict[str, pd.DataFrame]], None] = case["mutate"]
    mutate(frames)
    datasets = _case_datasets(case["suite"], frames)
    suite = _suite(case["suite"])

    blocked = False
    try:
        run_checkpoint(
            datasets,
            [suite],
            commit=commit,
            owner=owner,
            warning_only=False,
            now=now,
        )
    except QualityGateError:
        blocked = True

    report = run_checkpoint(
        datasets,
        [suite],
        commit=commit,
        owner=owner,
        warning_only=True,
        now=now,
    )
    rules = {rule.id: rule.as_dict() for rule in report.suites[0].rules}
    observed = rules[case["rule"]]
    as_expected = observed["status"] == case["expected"]
    if case["gate_blocked"]:
        as_expected = as_expected and blocked
    else:
        as_expected = as_expected and not blocked and report.status == "pass"

    records = _quarantine_records(case, frames, now)
    return {
        "id": case["id"],
        "title": case["title"],
        "generated_at": now.isoformat(),
        "commit": commit,
        "owner": owner,
        "suite": suite.name,
        "dataset": suite.dataset,
        "mutation": case["mutation"],
        "expected": {
            "rule": case["rule"],
            "severity": case["severity"],
            "status": case["expected"],
            "gate_blocked": case["gate_blocked"],
        },
        "observed": {
            "rule": observed,
            "suite_status": report.suites[0].status,
            "checkpoint_status": report.status,
            "gate_blocked": blocked,
        },
        "quarantine_action": case["quarantine_action"],
        "quarantine_records": records,
        "as_expected": as_expected,
    }


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=EVIDENCE_DIR,
        help="directory for DQ evidence (default: evidence/dq)",
    )
    args = parser.parse_args()

    now = _utc_now()
    stamp = _stamp(now)
    commit = _commit()
    output_dir: Path = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    fixture_datasets = set(_clean_frames())
    baseline_suites = [
        suite for suite in suites_for("all") if suite.dataset in fixture_datasets
    ]
    baseline = run_checkpoint(
        _copy_frames(),
        baseline_suites,
        commit=commit,
        owner=OWNER,
        warning_only=False,
        now=now,
    )
    baseline_payload = baseline.as_dict()

    cases = [
        _run_case(case, commit=commit, owner=OWNER, now=now) for case in CASES
    ]

    report = {
        "generated_at": now.isoformat(),
        "commit": commit,
        "owner": OWNER,
        "baseline": baseline_payload,
        "cases": cases,
        "summary": {
            "total": len(cases),
            "as_expected": sum(1 for case in cases if case["as_expected"]),
            "critical_blocked": sum(
                1
                for case in cases
                if case["expected"]["severity"] == "critical"
                and case["observed"]["gate_blocked"]
            ),
            "warnings_continue": sum(
                1
                for case in cases
                if case["expected"]["severity"] == "warning"
                and case["observed"]["checkpoint_status"] == "pass"
            ),
        },
    }

    _write_json(output_dir / f"dq_report_c3d_{stamp}.json", report)
    for case in cases:
        _write_json(output_dir / f"{case['id']}_{stamp}.json", case)

    quarantine_path = output_dir / f"quarantine_c3d_{stamp}.jsonl"
    records = [
        record for case in cases for record in case["quarantine_records"]
    ]
    quarantine_path.write_text(
        "".join(
            json.dumps(record, default=str, sort_keys=True) + "\n"
            for record in records
        ),
        encoding="utf-8",
    )

    print(
        json.dumps(
            {
                "report": str(output_dir / f"dq_report_c3d_{stamp}.json"),
                "quarantine": str(quarantine_path),
                "summary": report["summary"],
                "baseline": baseline_payload["status"],
            },
            indent=2,
        )
    )
    return 0 if report["summary"]["as_expected"] == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
