"""Cause-context endpoints (B2)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, Response

from bmip.api.deps import (
    FALLBACK_RESPONSES,
    build_meta,
    freshness_payload,
    get_clock,
    get_lake,
    get_repository,
    get_settings,
    page_limit,
    validate_symbol,
    window,
)
from bmip.api.errors import ApiProblem
from bmip.api.lake import LakeUnavailable
from bmip.api.models import (
    ContextCausesOut,
    ContextHour,
    ContextLatestOut,
    ContextPriceLink,
)
from bmip.common.config import Settings
from bmip.common.logging import get_logger
from bmip.serving.repository import ServingRepository
from bmip.transform.topics import TOPICS

log = get_logger(__name__)
router = APIRouter(prefix="/context", tags=["context"])


@router.get(
    "/latest",
    response_model=ContextLatestOut,
    summary="Latest hourly cause context rows for a topic",
    responses=FALLBACK_RESPONSES,
)
def context_latest(
    request: Request,
    response: Response,
    symbol: str = Query("BTCUSDT", description="Topic symbol, or MARKET"),
    start: datetime | None = Query(None, alias="from"),
    end: datetime | None = Query(None, alias="to"),
    repository: ServingRepository = Depends(get_repository),
    lake=Depends(get_lake),
    settings: Settings = Depends(get_settings),
) -> ContextLatestOut:
    topic = _topic(symbol)
    start, end = window(start, end, settings)
    try:
        rows = lake.context_hourly_range(
            topic, start, end, max(settings.serving_page_size_max, 100)
        )
        source, stale = "lake", False
    except LakeUnavailable as exc:
        log.warning(
            "context hourly range falling back to serving",
            extra={"ctx_reason": f"{type(exc).__name__}: {exc}"},
        )
        request.app.state.metrics["fallbacks"] += 1
        rows = repository.context_latest(topic, start=start, end=end)
        source, stale = "serving", True

    latest_rows = _latest_context_rows(rows)

    now, clock = get_clock(request)
    response.headers["X-Data-Source"] = source
    response.headers["X-Data-Stale"] = "true" if stale else "false"
    return ContextLatestOut(
        data=[ContextHour.model_validate(row) for row in latest_rows],
        meta=build_meta(
            request,
            source=source,
            stale=stale,
            freshness=freshness_payload(
                repository.freshness_one("context"), now=now, clock=clock
            ),
            count=len(latest_rows),
        ),
    )


@router.get(
    "/causes",
    response_model=ContextCausesOut,
    summary="Context categories linked to the next hour's price move",
    responses=FALLBACK_RESPONSES,
)
def context_causes(
    request: Request,
    response: Response,
    symbol: str | None = Query(None, description="Optional market symbol filter"),
    start: datetime | None = Query(None, alias="from"),
    end: datetime | None = Query(None, alias="to"),
    limit: int | None = Query(None),
    repository: ServingRepository = Depends(get_repository),
    lake=Depends(get_lake),
    settings: Settings = Depends(get_settings),
) -> ContextCausesOut:
    cleaned = validate_symbol(symbol, settings) if symbol else None
    start, end = window(start, end, settings)
    size = page_limit(limit, settings)
    try:
        rows = lake.context_price_link_range(cleaned, start, end, size)
        source, stale = "lake", False
    except LakeUnavailable as exc:
        log.warning(
            "context price link range falling back to serving",
            extra={"ctx_reason": f"{type(exc).__name__}: {exc}"},
        )
        request.app.state.metrics["fallbacks"] += 1
        page = repository.context_price_link_range(
            cleaned, start=start, end=end, limit=size
        )
        rows = page.rows
        source, stale = "serving", True

    rows.sort(
        key=lambda row: (row["window_start"], str(row.get("symbol") or "")),
        reverse=True,
    )
    now, clock = get_clock(request)
    response.headers["X-Data-Source"] = source
    response.headers["X-Data-Stale"] = "true" if stale else "false"
    return ContextCausesOut(
        data=[ContextPriceLink.model_validate(row) for row in rows],
        meta=build_meta(
            request,
            source=source,
            stale=stale,
            freshness=freshness_payload(
                repository.freshness_one("context"), now=now, clock=clock
            ),
            count=len(rows),
        ),
    )


def _latest_context_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not rows:
        return []
    latest = max(row["window_start"] for row in rows)
    latest_rows = [row for row in rows if row["window_start"] == latest]
    latest_rows.sort(
        key=lambda row: (
            str(row.get("category") or ""),
            str(row.get("direction") or ""),
        )
    )
    return latest_rows


def _topic(value: str) -> str:
    cleaned = (value or "").strip().upper()
    if cleaned not in TOPICS:
        raise ApiProblem(
            400,
            "unknown-topic",
            "Unknown topic",
            f"Topic must be one of {list(TOPICS)}; got {value!r}.",
        )
    return cleaned
