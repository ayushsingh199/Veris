"""Tests for ApproximateTokenizer."""

from __future__ import annotations

from veris.llm.tokenizer import ApproximateTokenizer


def test_count_returns_zero_for_empty_text() -> None:
    """An empty string has zero estimated tokens."""
    assert ApproximateTokenizer().count("") == 0


def test_count_returns_at_least_one_for_short_text() -> None:
    """A very short non-empty string still estimates at least one token."""
    assert ApproximateTokenizer().count("hi") >= 1


def test_count_scales_with_text_length() -> None:
    """Longer text yields a larger estimate than shorter text."""
    tokenizer = ApproximateTokenizer()
    short_count = tokenizer.count("a" * 10)
    long_count = tokenizer.count("a" * 1000)

    assert long_count > short_count
