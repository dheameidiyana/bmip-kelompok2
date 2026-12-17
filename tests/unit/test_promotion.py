from __future__ import annotations

from typing import Any

import pytest

from bmip.ml import registry
from bmip.ml.registry import apply_promotion, promotion_plan


class FakeMlflowClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str]] = []

    def set_registered_model_alias(
        self, model_name: str, alias: str, version: str
    ) -> None:
        self.calls.append((model_name, alias, version))


@pytest.fixture
def serving_calls(monkeypatch: pytest.MonkeyPatch) -> dict[str, list[dict[str, Any]]]:
    calls: dict[str, list[dict[str, Any]]] = {
        "upsert": [],
        "archive": [],
        "decision": [],
    }
    monkeypatch.setattr(
        registry,
        "upsert_model_metric",
        lambda _settings, **kwargs: calls["upsert"].append(kwargs),
    )
    monkeypatch.setattr(
        registry,
        "archive_champion_metrics",
        lambda _settings, **kwargs: calls["archive"].append(kwargs),
    )
    monkeypatch.setattr(
        registry,
        "record_decision",
        lambda _settings, **kwargs: calls["decision"].append(kwargs),
    )
    return calls


def test_promotion_plan_accepts_a_better_challenger_and_archives_old_champion():
    result = promotion_plan(
        gate_pass=True,
        champion_before="2",
        candidate_version="4",
    )

    assert result == {
        "decision": "promoted",
        "champion_before": "2",
        "champion_after": "4",
        "archived_version": "2",
    }


def test_promotion_plan_rejects_a_worse_challenger_and_keeps_champion():
    result = promotion_plan(
        gate_pass=False,
        champion_before="2",
        candidate_version="4",
    )

    assert result["decision"] == "rejected"
    assert result["champion_after"] == "2"
    assert result["archived_version"] is None


def test_promotion_plan_handles_the_first_champion():
    result = promotion_plan(
        gate_pass=True,
        champion_before=None,
        candidate_version="1",
    )

    assert result["champion_after"] == "1"
    assert result["archived_version"] is None


def test_apply_promotion_moves_aliases_and_mirrors_serving_on_accept(serving_calls):
    client = FakeMlflowClient()
    plan = promotion_plan(gate_pass=True, champion_before="2", candidate_version="4")
    metrics = {"gate": {"mae_improvement": 0.08}}

    result = apply_promotion(
        client,
        object(),
        candidate_version="4",
        plan=plan,
        metrics=metrics,
        reason="better challenger",
    )

    assert client.calls == [
        ("volatility_model", "challenger", "4"),
        ("volatility_model", "archived", "2"),
        ("volatility_model", "champion", "4"),
    ]
    assert result["decision"] == "promoted"
    assert result["champion"] is True
    assert result["champion_after"] == "4"
    assert serving_calls["upsert"] == [
        {
            "version": "4",
            "alias": "champion",
            "metrics": metrics,
            "model_name": "volatility_model",
        }
    ]
    assert serving_calls["archive"] == [
        {"new_champion_version": "4", "model_name": "volatility_model"}
    ]
    assert serving_calls["decision"] == [
        {
            "champion_version": "4",
            "challenger_version": "4",
            "decision": "promoted",
            "reason": "better challenger",
            "metrics": metrics,
            "decision_ts": None,
            "model_name": "volatility_model",
        }
    ]


def test_apply_promotion_keeps_champion_and_records_rejection(serving_calls):
    client = FakeMlflowClient()
    plan = promotion_plan(gate_pass=False, champion_before="2", candidate_version="5")

    result = apply_promotion(
        client,
        object(),
        candidate_version="5",
        plan=plan,
        metrics={"gate": {"mae_improvement": 0.01}},
        reason="gate rejected",
    )

    assert client.calls == [("volatility_model", "challenger", "5")]
    assert result["decision"] == "rejected"
    assert result["champion"] is False
    assert result["champion_after"] == "2"
    assert serving_calls["upsert"][0]["alias"] == "challenger"
    assert serving_calls["archive"] == []
    assert serving_calls["decision"][0]["decision"] == "rejected"
    assert serving_calls["decision"][0]["champion_version"] == "2"


def test_apply_promotion_can_update_mlflow_only_for_a_rehearsal_model(
    serving_calls,
):
    client = FakeMlflowClient()
    plan = promotion_plan(gate_pass=True, champion_before="1", candidate_version="2")

    result = apply_promotion(
        client,
        None,
        candidate_version="2",
        plan=plan,
        metrics={},
        reason="rehearsal",
        model_name="volatility_model_c4_check",
    )

    assert result["decision"] == "promoted"
    assert client.calls == [
        ("volatility_model_c4_check", "challenger", "2"),
        ("volatility_model_c4_check", "archived", "1"),
        ("volatility_model_c4_check", "champion", "2"),
    ]
    assert serving_calls == {"upsert": [], "archive": [], "decision": []}
