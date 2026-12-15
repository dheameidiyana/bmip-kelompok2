"""Unit tests for the deterministic cause-context classifier (B2)."""

from __future__ import annotations

import pytest

from bmip.transform.context import (
    CAUSE_CATEGORIES,
    DIRECTIONS,
    MODEL_VERSION,
    OTHER_CATEGORY,
    classify_context,
)


def test_approved_labels_and_defaults():
    result = classify_context("Nothing to see here", [])
    assert result.cause_category == OTHER_CATEGORY
    assert result.cause_direction == "neutral"
    assert result.context_keywords == ()
    assert result.confidence == pytest.approx(0.3)
    assert result.model_version == MODEL_VERSION
    assert result.as_dict()["context_keywords"] == []


@pytest.mark.parametrize(
    ("text", "category"),
    [
        ("SEC sues exchange over unregistered token sale", "regulation"),
        ("BlackRock spot ETF inflows hit a record", "etf_institutional"),
        ("Fed raises rates as CPI inflation stays high", "macro"),
        ("Ledger confirms security flaw as hackers exploit private keys", "security_incident"),
        ("Bitcoin developers ship Taproot upgrade and quantum cryptography patch", "technical"),
        ("Merchants accept Bitcoin payments with a QR code", "adoption"),
        ("New tokenomics: staking rewards and token unlock schedule", "tokenomics"),
        ("Binance and Coinbase list new token as stablecoin inflows rise", "exchange"),
        ("Fear and greed index shows panic as BTC rally fades", "sentiment_hype"),
    ],
)
def test_category_rules_cover_the_approved_taxonomy(text, category):
    result = classify_context(text, [])
    assert category in CAUSE_CATEGORIES
    assert result.cause_category == category
    assert result.cause_category in CAUSE_CATEGORIES
    assert result.cause_direction in DIRECTIONS
    assert result.model_version == MODEL_VERSION
    assert result.context_keywords
    assert 0.3 <= result.confidence <= 0.95


def test_hashtags_from_the_silver_field_are_used():
    result = classify_context("watching flows", ["#ETF"])
    assert result.cause_category == "etf_institutional"
    assert "etf" in result.context_keywords


def test_direction_lexicon_is_bullish_bearish_or_neutral():
    bullish = classify_context("Bitcoin breakout rally to a new all-time high")
    bearish = classify_context("Exchange hacked, BTC crashes and users panic")
    neutral = classify_context("Bitcoin trades sideways while traders wait")
    assert bullish.cause_direction == "bullish"
    assert bearish.cause_direction == "bearish"
    assert neutral.cause_direction == "neutral"


def test_confidence_grows_with_matched_keyword_count_and_has_a_cap():
    one = classify_context("Merchants")
    many = classify_context(
        "Merchants accept Bitcoin payments with a QR code, wallet support, adoption and swap"
    )
    assert one.confidence <= many.confidence <= 0.95
    assert one.confidence == pytest.approx(0.7)
    assert many.confidence == pytest.approx(
        min(0.95, 0.7 + 0.1 * (len(many.context_keywords) - 1))
    )


def test_classification_is_deterministic():
    first = classify_context("Fed rate hikes pressure BTC as fear rises", ["crypto"])
    second = classify_context("Fed rate hikes pressure BTC as fear rises", ["crypto"])
    assert first == second
