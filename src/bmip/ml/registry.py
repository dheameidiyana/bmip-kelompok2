"""Mirror MLflow model metadata into the serving registry tables."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from bmip.common.config import Settings

MODEL_NAME = "volatility_model"


def upsert_model_metric(
    settings: Settings,
    *,
    version: str,
    alias: str | None,
    metrics: dict[str, Any],
    model_name: str = MODEL_NAME,
) -> None:
    with psycopg.connect(settings.postgres_dsn) as connection:
        connection.execute(
            """
            INSERT INTO serving.model_metrics
                (model_name, version, alias, metrics, created_at)
            VALUES (%s, %s, %s, %s, now())
            ON CONFLICT (model_name, version) DO UPDATE SET
                alias = EXCLUDED.alias,
                metrics = EXCLUDED.metrics,
                created_at = now()
            """,
            (model_name, version, alias, Jsonb(metrics)),
        )
        connection.commit()


def promotion_plan(
    *,
    gate_pass: bool,
    champion_before: str | None,
    candidate_version: str,
) -> dict[str, str | None]:
    archived = (
        champion_before
        if gate_pass
        and champion_before is not None
        and champion_before != candidate_version
        else None
    )
    return {
        "decision": "promoted" if gate_pass else "rejected",
        "champion_before": champion_before,
        "champion_after": candidate_version if gate_pass else champion_before,
        "archived_version": archived,
    }


def apply_promotion(
    client: Any,
    settings: Settings | None,
    *,
    candidate_version: str,
    plan: dict[str, str | None],
    metrics: dict[str, Any],
    reason: str,
    decision_ts: datetime | None = None,
    model_name: str = MODEL_NAME,
) -> dict[str, Any]:
    """Apply a promotion plan to live MLflow aliases and the serving mirror.

    Every candidate becomes the ``challenger`` alias. A promoted candidate also
    becomes ``champion`` and the previous champion moves to ``archived``; a
    rejected candidate never changes the champion alias.
    """
    promoted = plan["decision"] == "promoted"
    client.set_registered_model_alias(model_name, "challenger", candidate_version)
    if promoted:
        archived_version = plan.get("archived_version")
        if archived_version:
            client.set_registered_model_alias(
                model_name, "archived", str(archived_version)
            )
        client.set_registered_model_alias(model_name, "champion", candidate_version)
    if settings is not None:
        upsert_model_metric(
            settings,
            version=candidate_version,
            alias="champion" if promoted else "challenger",
            metrics=metrics,
            model_name=model_name,
        )
        if promoted:
            archive_champion_metrics(
                settings,
                new_champion_version=candidate_version,
                model_name=model_name,
            )
        record_decision(
            settings,
            champion_version=plan.get("champion_after"),
            challenger_version=candidate_version,
            decision=plan["decision"],
            reason=reason,
            metrics=metrics,
            decision_ts=decision_ts,
            model_name=model_name,
        )
    return {
        "version": candidate_version,
        "gate_pass": promoted,
        "champion": promoted,
        **plan,
    }


def archive_champion_metrics(
    settings: Settings,
    *,
    new_champion_version: str,
    model_name: str = MODEL_NAME,
) -> None:
    with psycopg.connect(settings.postgres_dsn) as connection:
        connection.execute(
            """
            UPDATE serving.model_metrics
            SET alias = 'archived', created_at = now()
            WHERE model_name = %s
              AND alias = 'champion'
              AND version <> %s
            """,
            (model_name, new_champion_version),
        )
        connection.commit()


def record_decision(
    settings: Settings,
    *,
    champion_version: str | None,
    challenger_version: str | None,
    decision: str,
    reason: str,
    metrics: dict[str, Any],
    decision_ts: datetime | None = None,
    model_name: str = MODEL_NAME,
) -> None:
    timestamp = decision_ts or datetime.now(UTC)
    with psycopg.connect(settings.postgres_dsn) as connection:
        connection.execute(
            """
            INSERT INTO serving.model_decisions
                (model_name, decision_ts, champion_version, challenger_version,
                 decision, reason, metrics)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (model_name, decision_ts) DO UPDATE SET
                champion_version = EXCLUDED.champion_version,
                challenger_version = EXCLUDED.challenger_version,
                decision = EXCLUDED.decision,
                reason = EXCLUDED.reason,
                metrics = EXCLUDED.metrics
            """,
            (
                model_name,
                timestamp,
                champion_version,
                challenger_version,
                decision,
                reason,
                Jsonb(metrics),
            ),
        )
        connection.commit()
