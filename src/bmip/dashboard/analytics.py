"""Pure pandas analytics for the dashboard.

The UI must not fabricate a correlation when the joined history is too short.
All functions return empty frames or explicit ``n`` counts so the caller can
show an honest "data belum cukup" state.
"""

from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd

MIN_PAIRS = 24
FULL_PAIRS = 48


def utc_frame(rows: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    frame["window_start"] = pd.to_datetime(frame["window_start"], utc=True).dt.tz_localize(None)
    return frame.sort_values("window_start").reset_index(drop=True)


def log_returns(frame: pd.DataFrame, column: str = "close") -> pd.Series:
    if frame.empty or column not in frame.columns:
        return pd.Series(dtype="float64")
    values = pd.to_numeric(frame[column], errors="coerce")
    returns = np.log(values / values.shift(1))
    return returns.replace([np.inf, -np.inf], np.nan)


def normalized(frame: pd.DataFrame, column: str = "close") -> pd.Series:
    if frame.empty or column not in frame.columns:
        return pd.Series(dtype="float64")
    values = pd.to_numeric(frame[column], errors="coerce")
    first = values.dropna()
    if first.empty or first.iloc[0] == 0:
        return pd.Series(index=frame.index, dtype="float64")
    return values / first.iloc[0] * 100.0


def align_close(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Inner-join close series on window_start; one column per symbol."""
    series = []
    for symbol, frame in frames.items():
        if frame.empty or "window_start" not in frame or "close" not in frame:
            continue
        item = frame.set_index("window_start")["close"].astype(float).rename(symbol)
        series.append(item)
    if not series:
        return pd.DataFrame()
    aligned = pd.concat(series, axis=1, join="inner").dropna(how="any")
    return aligned.sort_index()


def returns_frame(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    aligned = align_close(frames)
    if aligned.empty:
        return aligned
    return np.log(aligned / aligned.shift(1)).replace([np.inf, -np.inf], np.nan).dropna(how="any")


def volatility_frame(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    series = []
    for symbol, frame in frames.items():
        if frame.empty or "window_start" not in frame or "realized_vol_1h" not in frame:
            continue
        item = frame.set_index("window_start")["realized_vol_1h"].astype(float).rename(symbol)
        series.append(item)
    if not series:
        return pd.DataFrame()
    return pd.concat(series, axis=1, join="inner").dropna(how="any").sort_index()


def correlation_matrix(frame: pd.DataFrame, method: str = "pearson") -> pd.DataFrame:
    if frame.empty or frame.shape[1] < 2 or len(frame) < MIN_PAIRS:
        return pd.DataFrame()
    return frame.corr(method=method)


def sample_status(n: int) -> str:
    if n >= FULL_PAIRS:
        return "full"
    if n >= MIN_PAIRS:
        return "small"
    return "insufficient"


def pairwise_summary(matrix: pd.DataFrame) -> pd.DataFrame:
    if matrix.empty:
        return pd.DataFrame(columns=["pair", "correlation"])
    rows = []
    columns = list(matrix.columns)
    for i, left in enumerate(columns):
        for right in columns[i + 1 :]:
            rows.append(
                {"pair": f"{left} / {right}", "correlation": float(matrix.loc[left, right])}
            )
    return pd.DataFrame(rows).sort_values("correlation", ascending=False).reset_index(drop=True)


def rolling_correlation(
    frame: pd.DataFrame,
    left: str,
    right: str,
    window: int = 24,
) -> pd.DataFrame:
    if frame.empty or left not in frame or right not in frame or len(frame) < window + 1:
        return pd.DataFrame(columns=["window_start", "correlation"])
    corr = frame[left].rolling(window).corr(frame[right]).dropna()
    result = corr.rename("correlation").reset_index()
    if "index" in result.columns:
        result = result.rename(columns={"index": "window_start"})
    return result


def lead_lag(
    frame: pd.DataFrame,
    left: str,
    right: str,
    max_lag: int = 3,
) -> pd.DataFrame:
    if frame.empty or left not in frame or right not in frame or len(frame) < MIN_PAIRS:
        return pd.DataFrame(columns=["lag", "correlation"])
    rows = []
    for lag in range(-max_lag, max_lag + 1):
        shifted = frame[right].shift(lag)
        pair = pd.concat([frame[left], shifted], axis=1).dropna()
        if len(pair) < MIN_PAIRS:
            continue
        rows.append({"lag": lag, "correlation": float(pair.iloc[:, 0].corr(pair.iloc[:, 1]))})
    return pd.DataFrame(rows)


def context_cause_summary(rows: list[dict]) -> pd.DataFrame:
    """Count dominant causes for hours when the next return was up or down.

    For an up hour the candidate is ``dominant_cause_up`` (top bullish cause);
    for a down hour it is ``dominant_cause_down`` (top bearish cause). Rows
    without a dominant cause or a clear direction are ignored instead of being
    forced into ``other``.
    """
    counts: Counter[tuple[str, str]] = Counter()
    for row in rows or []:
        move = row.get("price_move")
        if move == "up":
            cause = row.get("dominant_cause_up")
        elif move == "down":
            cause = row.get("dominant_cause_down")
        else:
            continue
        if cause:
            counts[(str(cause), str(move))] += 1
    if not counts:
        return pd.DataFrame(columns=["cause", "up_count", "down_count", "total"])
    causes = sorted({cause for cause, _ in counts})
    frame = pd.DataFrame(
        [
            {
                "cause": cause,
                "up_count": counts.get((cause, "up"), 0),
                "down_count": counts.get((cause, "down"), 0),
            }
            for cause in causes
        ]
    )
    frame["total"] = frame["up_count"] + frame["down_count"]
    return frame.sort_values(
        ["total", "cause"], ascending=[False, True]
    ).reset_index(drop=True)


def context_keyword_ranking(rows: list[dict], top: int = 10) -> pd.DataFrame:
    """Rank keywords from the latest context buckets by how often they appear."""
    counts: Counter[str] = Counter()
    for row in rows or []:
        for keyword in row.get("top_keywords") or []:
            if keyword:
                counts[str(keyword)] += 1
    if not counts:
        return pd.DataFrame(columns=["keyword", "count"])
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:top]
    return pd.DataFrame(ranked, columns=["keyword", "count"])


def panel_state(payload: dict | None) -> dict[str, str | bool]:
    """Summarise a Query API payload for a dashboard freshness notice."""
    meta = (payload or {}).get("meta") or {}
    source = str(meta.get("source") or "unknown")
    stale = bool(meta.get("stale"))
    freshness = meta.get("freshness") or {}
    freshness_status = str(freshness.get("status") or "unknown")
    fallback = source == "serving" or stale
    if fallback:
        level = "warning"
        message = (
            f"Sumber data: serving fallback; freshness {freshness_status}. "
            "Angka ini bisa tertinggal dari lakehouse."
        )
    elif freshness_status in {"stale", "warn", "unknown"}:
        level = "warning"
        message = f"Sumber data: {source}; freshness {freshness_status}."
    else:
        level = "caption"
        message = f"Sumber data: {source}; freshness {freshness_status}."
    return {
        "source": source,
        "stale": stale,
        "freshness": freshness_status,
        "level": level,
        "message": message,
    }


def model_insight(model: dict | None) -> str:
    """One-line model identity and test/gate summary for the dashboard KPI."""
    if not model or model.get("status") != "available":
        return "Belum ada model champion yang terdaftar."
    version = model.get("version") or "-"
    alias = model.get("alias") or "-"
    metrics = model.get("metrics") or {}
    test = metrics.get("test") or {}
    gate = metrics.get("gate") or {}
    parts = [f"Model v{version} ({alias})"]
    symbol = metrics.get("latest_prediction_symbol")
    if symbol:
        parts.append(f"prediksi {symbol}")
    mae = test.get("mae")
    if isinstance(mae, (int, float)) and not isinstance(mae, bool):
        parts.append(f"test MAE {mae:.10f}")
    improvement = gate.get("mae_improvement")
    if isinstance(improvement, (int, float)) and not isinstance(improvement, bool):
        parts.append(f"gate {improvement:+.2%}")
    return " · ".join(parts)


def latest_topic_table(payloads: dict[str, dict]) -> pd.DataFrame:
    """Build one latest-row-per-topic table for the sentiment tab."""
    columns = [
        "topic",
        "window_start",
        "post_count",
        "unique_authors",
        "mean_sentiment",
        "positive_share",
        "negative_share",
        "sentiment_model_version",
        "source",
        "freshness",
    ]
    rows: list[dict] = []
    for topic, payload in (payloads or {}).items():
        data = (payload or {}).get("data") or []
        if not data:
            continue
        latest = max(data, key=lambda row: str(row.get("window_start") or ""))
        state = panel_state(payload)
        rows.append(
            {
                "topic": topic,
                "window_start": latest.get("window_start"),
                "post_count": latest.get("post_count"),
                "unique_authors": latest.get("unique_authors"),
                "mean_sentiment": latest.get("mean_sentiment"),
                "positive_share": latest.get("positive_share"),
                "negative_share": latest.get("negative_share"),
                "sentiment_model_version": latest.get("sentiment_model_version"),
                "source": state["source"],
                "freshness": state["freshness"],
            }
        )
    if not rows:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(rows, columns=columns)
