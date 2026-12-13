"""Unit tests for the deterministic topic matcher (B1)."""

from __future__ import annotations

from bmip.transform.topics import (
    CASHTAG_CONFIDENCE,
    FALLBACK_CONFIDENCE,
    HASHTAG_CONFIDENCE,
    KEYWORD_CONFIDENCE,
    MARKET_TOPIC,
    TOPICS,
    match_topics,
    normalise_hashtags,
)


def by_topic(matches):
    return {match.topic: match for match in matches}


def test_cashtag_wins_with_full_confidence():
    matches = by_topic(match_topics("$BTC breaking out while $ETH lags"))
    assert set(matches) == {"BTCUSDT", "ETHUSDT"}
    assert matches["BTCUSDT"].match_type == "cashtag"
    assert matches["BTCUSDT"].confidence == CASHTAG_CONFIDENCE
    assert matches["ETHUSDT"].confidence == CASHTAG_CONFIDENCE


def test_hashtag_confidence_and_case_insensitive_aliases():
    matches = match_topics("feeling bullish", ["#Bitcoin", "ethereum"])
    assert [match.topic for match in matches] == ["BTCUSDT", "ETHUSDT"]
    assert {match.match_type for match in matches} == {"hashtag"}
    assert {match.confidence for match in matches} == {HASHTAG_CONFIDENCE}


def test_keyword_needs_a_word_boundary():
    assert match_topics("bitcoin cash is not bitcoin")[0].match_type == "keyword"
    assert match_topics("bitcoiner and etherer") == [
        match_topics("nothing to see")[0]
    ]
    keyword = by_topic(match_topics("watching BNB and XRP today"))
    assert set(keyword) == {"BNBUSDT", "XRPUSDT"}
    assert keyword["BNBUSDT"].confidence == KEYWORD_CONFIDENCE


def test_cashtag_beats_keyword_for_the_same_topic():
    matches = match_topics("$BTC btc bitcoin")
    assert len(matches) == 1
    assert matches[0].topic == "BTCUSDT"
    assert matches[0].match_type == "cashtag"


def test_unmatched_post_falls_back_to_market():
    matches = match_topics("nothing to see here", [])
    assert len(matches) == 1
    assert matches[0].topic == MARKET_TOPIC
    assert matches[0].match_type == "fallback"
    assert matches[0].confidence == FALLBACK_CONFIDENCE
    assert MARKET_TOPIC in TOPICS


def test_normalise_hashtags_strips_prefix_and_deduplicates():
    assert normalise_hashtags(["#BTC", " btc ", "", "#Bitcoin", None]) == (
        "btc",
        "bitcoin",
    )
