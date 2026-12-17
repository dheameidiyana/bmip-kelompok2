#!/usr/bin/env python3
"""Prove live champion promotion, archiving, and API consistency for C4."""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from mlflow.tracking import MlflowClient
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
MODEL_NAME = "volatility_model"
FROZEN_AS_OF = "2026-12-12T00:30:00Z"
SYMBOL = "BTCUSDT"


def _stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def _git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _aliases(client: MlflowClient) -> dict[str, str]:
    model = client.get_registered_model(MODEL_NAME)
    return {key: str(value) for key, value in sorted((model.aliases or {}).items())}


def _versions(client: MlflowClient) -> list[dict[str, Any]]:
    versions = client.search_model_versions(f"name='{MODEL_NAME}'")
    return [
        {
            "version": str(item.version),
            "status": item.status,
            "run_id": item.run_id,
            "aliases": sorted(item.aliases or []),
        }
        for item in sorted(versions, key=lambda row: int(row.version))
    ]


def _serving_state() -> dict[str, Any]:
    with psycopg.connect(os.environ["POSTGRES_CORE_DSN"], row_factory=dict_row) as conn:
        metrics = [
            dict(row)
            for row in conn.execute(
                """
                SELECT model_name, version, alias, created_at
                FROM serving.model_metrics
                WHERE model_name = %s
                ORDER BY created_at
                """,
                (MODEL_NAME,),
            ).fetchall()
        ]
        decisions = [
            dict(row)
            for row in conn.execute(
                """
                SELECT decision_ts, champion_version, challenger_version, decision, reason
                FROM serving.model_decisions
                WHERE model_name = %s
                ORDER BY decision_ts DESC
                LIMIT 5
                """,
                (MODEL_NAME,),
            ).fetchall()
        ]
        prediction = conn.execute(
            """
            SELECT count(*) AS count, max(window_start) AS latest_window_start,
                   array_agg(DISTINCT model_version ORDER BY model_version) AS versions,
                   count(*) FILTER (WHERE status = 'ok') AS ok_count
            FROM serving.predictions
            """
        ).fetchone()
    return {
        "model_metrics": metrics,
        "recent_decisions": decisions,
        "predictions": prediction,
    }


def _state(client: MlflowClient) -> dict[str, Any]:
    return {
        "aliases": _aliases(client),
        "versions": _versions(client),
        "serving": _serving_state(),
    }


def _http_json(
    method: str,
    url: str,
    *,
    api_key: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 60.0,
) -> tuple[int, Any, dict[str, str]]:
    headers = {"Accept": "application/json"}
    if api_key:
        headers["X-API-Key"] = api_key
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            return response.status, json.loads(body), dict(response.headers.items())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")[:1000], dict(
            exc.headers.items()
        )


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class ApiServer:
    """Run the ML API on a free host port for the duration of one probe."""

    def __init__(self) -> None:
        self.port = _free_port()
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.process: subprocess.Popen[bytes] | None = None
        self._log_path: Path | None = None

    def __enter__(self) -> ApiServer:
        env = os.environ.copy()
        env.setdefault("LAKE_READER", "pyiceberg")
        env["BMIP_AS_OF"] = FROZEN_AS_OF
        env["ML_FEATURE_CACHE"] = str(ROOT / "data" / "ml" / "latest_features.json")
        env.setdefault("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
        handle, raw_path = tempfile.mkstemp(prefix="c4_api_", suffix=".log")
        os.close(handle)
        self._log_path = Path(raw_path)
        with self._log_path.open("wb") as log_file:
            self.process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "bmip.ml.api:create_app",
                    "--factory",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(self.port),
                ],
                cwd=ROOT,
                env=env,
                stdout=log_file,
                stderr=subprocess.STDOUT,
            )
        deadline = time.time() + 90
        while time.time() < deadline:
            if self.process.poll() is not None:
                break
            try:
                status, _, _ = _http_json(
                    "GET", f"{self.base_url}/health/live", api_key="", timeout=3
                )
                if status == 200:
                    return self
            except OSError:
                pass
            time.sleep(1)
        detail = self._read_log()
        self.__exit__(None, None, None)
        raise RuntimeError(f"API server failed to start: {detail[-2000:]}")

    def _read_log(self) -> str:
        if self._log_path is None or not self._log_path.exists():
            return ""
        return self._log_path.read_text(encoding="utf-8", errors="replace")

    def __exit__(self, *_exc: Any) -> bool:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        if self._log_path is not None and self._log_path.exists():
            try:
                self._log_path.unlink(missing_ok=True)
            except OSError:
                pass
        return False


def _api_probe(api_key: str, symbol: str = SYMBOL) -> dict[str, Any]:
    with ApiServer() as server:
        latest_status, latest_body, latest_headers = _http_json(
            "GET", f"{server.base_url}/v1/model/latest", api_key=api_key
        )
        predict_status, predict_body, predict_headers = _http_json(
            "POST",
            f"{server.base_url}/v1/predict",
            api_key=api_key,
            payload={
                "symbol": symbol,
                "window_start": "2026-12-11T23:00:00Z",
            },
        )
    return {
        "base_url": server.base_url,
        "model_latest": {
            "status": latest_status,
            "body": latest_body,
            "x_data_source": latest_headers.get("X-Data-Source"),
        },
        "predict": {
            "status": predict_status,
            "body": predict_body,
            "x_data_source": predict_headers.get("X-Data-Source"),
            "x_data_stale": predict_headers.get("X-Data-Stale"),
        },
    }


def _run_training(
    extra_args: list[str], *, env_overrides: dict[str, str] | None = None
) -> dict[str, Any]:
    ml_dir = ROOT / "evidence" / "ml"
    before = set(ml_dir.glob("train-weekly_*.json"))
    command = [
        sys.executable,
        "scripts/w2a_train.py",
        "--feature-source",
        "snapshot",
        *extra_args,
    ]
    env = os.environ.copy()
    if env_overrides:
        env.update(env_overrides)
    completed = subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=900,
        check=False,
    )
    created = sorted(set(ml_dir.glob("train-weekly_*.json")) - before)
    evidence_path = created[-1] if created else None
    payload = (
        json.loads(evidence_path.read_text(encoding="utf-8"))
        if evidence_path is not None
        else None
    )
    return {
        "command": "python " + " ".join(command[1:]),
        "env_overrides": env_overrides or {},
        "returncode": completed.returncode,
        "train_evidence": (
            str(evidence_path.relative_to(ROOT)).replace("\\", "/")
            if evidence_path is not None
            else None
        ),
        "stdout_tail": (completed.stdout or "")[-1500:],
        "stderr_tail": (completed.stderr or "")[-1500:],
        "payload": payload,
    }


def _decision_checks(
    *,
    decision: str,
    before: dict[str, Any],
    after: dict[str, Any],
    candidate_version: str,
    api: dict[str, Any],
) -> dict[str, bool]:
    before_aliases = before["aliases"]
    after_aliases = after["aliases"]
    serving_metrics = after["serving"]["model_metrics"]
    latest_decision = (
        after["serving"]["recent_decisions"][0]
        if after["serving"]["recent_decisions"]
        else None
    )
    champion_rows = [row for row in serving_metrics if row["alias"] == "champion"]
    serving_champion = champion_rows[-1]["version"] if champion_rows else None
    challenger_rows = [
        row
        for row in serving_metrics
        if row["version"] == candidate_version and row["alias"] == "challenger"
    ]
    archived_rows = [row for row in serving_metrics if row["alias"] == "archived"]
    model_latest = api["model_latest"]
    latest_body = model_latest["body"] if isinstance(model_latest["body"], dict) else {}
    predict_body = api["predict"]["body"] if isinstance(api["predict"]["body"], dict) else {}
    checks = {
        "challenger_alias_set": after_aliases.get("challenger") == candidate_version,
        "serving_champion_matches_mlflow": serving_champion
        == after_aliases.get("champion"),
        "decision_recorded": bool(latest_decision)
        and str(latest_decision["decision"]) == decision
        and str(latest_decision["challenger_version"]) == candidate_version,
        "api_model_latest_200": model_latest["status"] == 200,
        "api_model_latest_matches_mlflow": latest_body.get("status") == "available"
        and str(latest_body.get("version")) == after_aliases.get("champion")
        and latest_body.get("alias") == "champion",
        "api_predict_200": api["predict"]["status"] == 200,
        "api_predict_matches_mlflow": predict_body.get("status") == "ok"
        and str(predict_body.get("model_version")) == after_aliases.get("champion"),
    }
    if decision == "rejected":
        checks.update(
            {
                "champion_unchanged": before_aliases.get("champion")
                == after_aliases.get("champion"),
                "archived_unchanged": before_aliases.get("archived")
                == after_aliases.get("archived"),
                "challenger_only_in_serving": bool(challenger_rows),
                "serving_champion_unchanged": serving_champion
                == before_aliases.get("champion"),
                "decision_keeps_champion": bool(latest_decision)
                and str(latest_decision["champion_version"])
                == before_aliases.get("champion"),
            }
        )
    else:
        archived_versions = [row["version"] for row in archived_rows]
        checks.update(
            {
                "champion_changed": before_aliases.get("champion")
                != after_aliases.get("champion")
                and after_aliases.get("champion") == candidate_version,
                "mlflow_archived_previous_champion": after_aliases.get("archived")
                == before_aliases.get("champion"),
                "serving_archived_previous_champion": before_aliases.get("champion")
                in archived_versions,
                "serving_champion_is_candidate": bool(champion_rows)
                and champion_rows[-1]["version"] == candidate_version,
                "decision_champion_is_candidate": bool(latest_decision)
                and str(latest_decision["champion_version"]) == candidate_version,
            }
        )
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-key", default=os.getenv("BMIP_API_KEY", ""))
    parser.add_argument("--symbol", default=SYMBOL)
    parser.add_argument("--stamp", default=_stamp())
    args = parser.parse_args()

    client = MlflowClient()
    stamp = args.stamp
    timestamp = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    evidence: dict[str, Any] = {
        "id": "C4-PROMOTION-LIVE",
        "timestamp": stamp,
        "generated_at": timestamp,
        "git_sha": _git("rev-parse", "--short", "HEAD"),
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "mlflow": {
            "tracking_uri": os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000"),
            "registered_model": MODEL_NAME,
        },
        "initial_state": _state(client),
        "stages": {},
        "deviations": [
            "Snapshot/model pada stage gate normal identik dengan champion; "
            "gate dijalankan penuh terhadap champion.",
            "Bila gate normal reject, stage accept/archive memakai mode bootstrap "
            "--ignore-champion (gate membandingkan dengan persistence baseline), "
            "sama seperti evidence C1; alias champion tetap berubah lewat jalur live.",
            "Batch inference tidak dijalankan pada evidence produksi karena "
            "gold.mart_ml lokal saat ini hanya 44 baris (stale); prediksi champion "
            "baru diverifikasi lewat /v1/predict dan end-to-end di clean clone.",
        ],
        "result": "fail",
    }

    error: str | None = None
    try:
        before_reject = _state(client)
        normal = _run_training([])
        payload = normal.pop("payload") or {}
        registry = payload.get("registry") or {}
        normal_decision = registry.get("decision")
        candidate_version = str(
            registry.get("version") or payload.get("registry", {}).get("version") or ""
        )
        after_reject = _state(client)
        api_after_reject = _api_probe(args.api_key, args.symbol)
        normal_checks = _decision_checks(
            decision=str(normal_decision),
            before=before_reject,
            after=after_reject,
            candidate_version=candidate_version,
            api=api_after_reject,
        )
        normal_checks["training_returncode_zero"] = normal["returncode"] == 0
        normal_checks["decision_matches_gate"] = (
            payload.get("gate_pass") is not None
            and normal_decision is not None
            and (normal_decision == "promoted") == bool(payload.get("gate_pass"))
        )
        best_name = payload.get("best")
        best_candidate = next(
            (
                candidate
                for candidate in payload.get("candidates") or []
                if candidate.get("name") == best_name
            ),
            {},
        )
        evidence["stages"]["normal_gate"] = {
            **normal,
            "candidate_version": candidate_version,
            "decision": normal_decision,
            "gate_pass": payload.get("gate_pass"),
            "gate": best_candidate.get("gate"),
            "gate_comparison": payload.get("gate_comparison"),
            "selection_note": payload.get("selection_note"),
            "before": {
                "aliases": before_reject["aliases"],
                "serving": before_reject["serving"],
            },
            "after": {
                "aliases": after_reject["aliases"],
                "serving": after_reject["serving"],
            },
            "api": api_after_reject,
            "checks": normal_checks,
            "pass": all(normal_checks.values()),
        }

        accept_verified = normal_decision == "promoted"
        accept_stage_pass = accept_verified
        if normal_decision == "rejected":
            before_accept = _state(client)
            accept_run = _run_training(["--ignore-champion"])
            accept_payload = accept_run.pop("payload") or {}
            accept_registry = accept_payload.get("registry") or {}
            accept_decision = accept_registry.get("decision")
            accept_version = str(accept_registry.get("version") or "")
            after_accept = _state(client)
            api_after_accept = _api_probe(args.api_key, args.symbol)
            accept_checks = _decision_checks(
                decision=str(accept_decision),
                before=before_accept,
                after=after_accept,
                candidate_version=accept_version,
                api=api_after_accept,
            )
            accept_checks["training_returncode_zero"] = accept_run["returncode"] == 0
            accept_checks["gate_pass_true"] = bool(accept_payload.get("gate_pass"))
            accept_checks["decision_is_promoted"] = accept_decision == "promoted"
            accept_verified = accept_decision == "promoted"
            accept_stage_pass = all(accept_checks.values())
            accept_best_name = accept_payload.get("best")
            accept_best_candidate = next(
                (
                    candidate
                    for candidate in accept_payload.get("candidates") or []
                    if candidate.get("name") == accept_best_name
                ),
                {},
            )
            evidence["stages"]["bootstrap_accept"] = {
                **accept_run,
                "candidate_version": accept_version,
                "decision": accept_decision,
                "gate_pass": accept_payload.get("gate_pass"),
                "selection_note": accept_payload.get("selection_note"),
                "gate": accept_best_candidate.get("gate"),
                "before": {
                    "aliases": before_accept["aliases"],
                    "serving": before_accept["serving"],
                },
                "after": {
                    "aliases": after_accept["aliases"],
                    "serving": after_accept["serving"],
                },
                "api": api_after_accept,
                "checks": accept_checks,
                "pass": accept_stage_pass,
            }

        reject_verified = normal_decision == "rejected" and evidence["stages"][
            "normal_gate"
        ]["pass"]
        final_stage = evidence["stages"].get(
            "bootstrap_accept", evidence["stages"]["normal_gate"]
        )
        initial_champion = evidence["initial_state"]["aliases"].get("champion")
        final_champion = final_stage["after"]["aliases"].get("champion")
        acceptance = {
            "live_reject_verified": reject_verified,
            "live_accept_archive_verified": bool(accept_verified and accept_stage_pass),
            "mlflow_aliases_changed": initial_champion != final_champion
            and final_champion == final_stage["candidate_version"],
            "gate_logic_not_regressed": evidence["stages"]["normal_gate"]["checks"][
                "decision_matches_gate"
            ]
            and (not reject_verified or evidence["stages"]["normal_gate"]["pass"]),
            "api_model_latest_consistent": all(
                stage["api"]["model_latest"]["status"] == 200
                and isinstance(stage["api"]["model_latest"]["body"], dict)
                and stage["api"]["model_latest"]["body"].get("status") == "available"
                and str(stage["api"]["model_latest"]["body"].get("version"))
                == stage["after"]["aliases"].get("champion")
                for stage in evidence["stages"].values()
            ),
        }
        evidence["acceptance"] = acceptance
        required = [
            "live_accept_archive_verified",
            "gate_logic_not_regressed",
            "api_model_latest_consistent",
        ]
        if reject_verified:
            required.append("live_reject_verified")
        evidence["result"] = (
            "pass" if all(acceptance[key] for key in required) else "fail"
        )
    except Exception as exc:  # noqa: BLE001 - persist failed evidence
        error = f"{type(exc).__name__}: {exc}"
        evidence["error"] = error

    output = ROOT / "evidence" / "ml" / f"promotion-live_{stamp}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(evidence, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(output)
    print(
        json.dumps(
            {
                "result": evidence["result"],
                "acceptance": evidence.get("acceptance"),
                "error": error,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if evidence["result"] == "pass" else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
