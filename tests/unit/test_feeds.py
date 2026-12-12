from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import httpx

from bmip.ingestion import feeds
from bmip.ingestion.feeds import (
    iter_static_market,
    iter_static_social,
    map_bluesky_post,
    parse_binance_vision_row,
    parse_binance_ws,
)
from bmip.ingestion.hashing import records_checksum

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_parse_binance_ws_maps_contract() -> None:
    raw = json.loads((FIXTURES / "binance_agg_trades.jsonl").read_text().splitlines()[0])
    record = parse_binance_ws(raw, "BTCUSDT")
    assert record is not None
    assert record["trade_id"] == 900000001
    assert record["price"] == 68000.5
    assert record["event_ts"] == "2026-11-10T14:00:01.123000Z"
    assert len(record["payload_hash"]) == 64


def test_parse_binance_vision_row_maps_event_time() -> None:
    row = {
        "agg_trade_id": "900000001",
        "price": "68000.50",
        "quantity": "0.0125",
        "first_trade_id": "1",
        "last_trade_id": "1",
        "transact_time": "1794319201123",
        "is_buyer_maker": "false",
        "is_best_match": "true",
    }
    record = parse_binance_vision_row(row, "ETHUSDT")
    assert record["source"] == "binance_vision"
    assert record["symbol"] == "ETHUSDT"
    assert record["event_ts"] == "2026-11-10T14:00:01.123000Z"
    assert record["is_buyer_maker"] is False


def test_map_bluesky_post_extracts_hashtags() -> None:
    posts = json.loads((FIXTURES / "bluesky_posts.json").read_text())
    record = map_bluesky_post(posts[0])
    assert record["post_uri"].startswith("at://")
    assert record["hashtags"] == ["bitcoin"]
    assert record["ingest_ts"].endswith("Z")
    assert record["raw_ref"].endswith("event_date=2026-11-10")


def test_bluesky_search_retries_429(monkeypatch) -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url)
        if len(calls) == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(200, json={"posts": []})

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def client_factory(**kwargs):
        return real_client(transport=transport, **kwargs)

    sleeps: list[float] = []
    monkeypatch.setattr(feeds.httpx, "Client", client_factory)
    monkeypatch.setattr(feeds.time, "sleep", sleeps.append)

    posts = list(feeds.iter_bluesky_search("bitcoin", max_pages=1))

    assert posts == []
    assert len(calls) == 2
    assert sleeps == [0.0]


def test_bluesky_search_passes_until(monkeypatch) -> None:
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(dict(request.url.params))
        return httpx.Response(200, json={"posts": []})

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def client_factory(**kwargs):
        return real_client(transport=transport, **kwargs)

    monkeypatch.setattr(feeds.httpx, "Client", client_factory)
    until = datetime(2026, 12, 10, 6, 0, tzinfo=UTC)
    list(feeds.iter_bluesky_search("bitcoin", max_pages=1, until=until))

    assert captured["until"].startswith("2026-12-10T06:00:00")


def test_static_replays_are_readable() -> None:
    assert len(list(iter_static_market(FIXTURES / "binance_agg_trades.jsonl"))) == 3
    assert len(list(iter_static_social(FIXTURES / "bluesky_posts.json"))) == 2


def test_checksum_is_order_independent() -> None:
    assert records_checksum(["a" * 64, "b" * 64]) == records_checksum(["b" * 64, "a" * 64])
