"""Deterministic topic matching for social posts (B1).

A topic is a trading pair (``BTCUSDT`` ... ``XRPUSDT``) or ``MARKET`` for a post
that mentions no symbol. A post can match more than one topic, and for each topic
the strongest signal wins: cashtag over hashtag over keyword. The function is
pure: no I/O, no model download, and the same input always yields the same rows.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

MARKET_TOPIC = "MARKET"
SYMBOL_TOPICS: tuple[str, ...] = (
    "BTCUSDT",
    "ETHUSDT",
    "BNBUSDT",
    "SOLUSDT",
    "XRPUSDT",
)
TOPICS: tuple[str, ...] = (*SYMBOL_TOPICS, MARKET_TOPIC)

CASHTAG_CONFIDENCE = 1.0
HASHTAG_CONFIDENCE = 0.9
KEYWORD_CONFIDENCE = 0.7
FALLBACK_CONFIDENCE = 0.5

_CASHTAG_BASE = {
    "BTCUSDT": "btc",
    "ETHUSDT": "eth",
    "BNBUSDT": "bnb",
    "SOLUSDT": "sol",
    "XRPUSDT": "xrp",
}

_ALIASES: dict[str, tuple[str, ...]] = {
    "BTCUSDT": ("bitcoin", "btc"),
    "ETHUSDT": ("ethereum", "ether", "eth"),
    "BNBUSDT": ("binance coin", "binancecoin", "bnb"),
    "SOLUSDT": ("solana", "sol"),
    "XRPUSDT": ("ripple", "xrp"),
}

_CASHTAG_RE = re.compile(r"\$([a-z0-9]{2,10})", re.IGNORECASE)
_KEYWORD_RES: dict[str, tuple[re.Pattern[str], ...]] = {
    topic: tuple(
        re.compile(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", re.IGNORECASE)
        for alias in aliases
    )
    for topic, aliases in _ALIASES.items()
}


@dataclass(frozen=True)
class TopicMatch:
    topic: str
    match_type: str
    confidence: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "topic": self.topic,
            "match_type": self.match_type,
            "confidence": self.confidence,
        }


def normalise_hashtags(hashtags: Iterable[Any]) -> tuple[str, ...]:
    """Lowercase, strip ``#``, drop blanks, and keep the first occurrence."""
    seen: list[str] = []
    for item in hashtags or ():
        if item is None:
            continue
        value = str(item).strip().lower().lstrip("#")
        if value and value not in seen:
            seen.append(value)
    return tuple(seen)


def match_topics(text: str, hashtags: Iterable[Any] = ()) -> list[TopicMatch]:
    """Return one match per topic mentioned, or a single ``MARKET`` fallback.

    Precedence per topic is cashtag (1.0) > hashtag (0.9) > keyword (0.7), so a
    post with ``$BTC #bitcoin`` produces one ``BTCUSDT`` row, not two.
    """
    lowered = (text or "").lower()
    cashtags = {match.group(1).lower() for match in _CASHTAG_RE.finditer(lowered)}
    tags = set(normalise_hashtags(hashtags))

    matches: list[TopicMatch] = []
    for topic in SYMBOL_TOPICS:
        if _CASHTAG_BASE[topic] in cashtags:
            matches.append(TopicMatch(topic, "cashtag", CASHTAG_CONFIDENCE))
        elif tags.intersection(_ALIASES[topic]):
            matches.append(TopicMatch(topic, "hashtag", HASHTAG_CONFIDENCE))
        elif any(pattern.search(lowered) for pattern in _KEYWORD_RES[topic]):
            matches.append(TopicMatch(topic, "keyword", KEYWORD_CONFIDENCE))

    if not matches:
        matches.append(TopicMatch(MARKET_TOPIC, "fallback", FALLBACK_CONFIDENCE))
    return matches
