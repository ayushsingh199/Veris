"""Lightweight, dependency-free token estimation for pre-flight use.

This is not a substitute for exact provider tokenization (e.g. `tiktoken`);
it exists only to produce a rough estimate before a request is sent, for
logging and future cost-budgeting tools. The authoritative token counts in
`ClassificationResult` always come from the provider's actual `usage`
response, never from this module.

A real tokenizer (`tiktoken`) was evaluated and rejected for this role: it
fetches its encoding tables over the network at first use, which is an
unnecessary and untestable dependency for a pre-flight estimate.
"""

from __future__ import annotations

import logging
from typing import Protocol

_LOGGER = logging.getLogger(__name__)
_CHARS_PER_TOKEN_ESTIMATE = 4.0


class Tokenizer(Protocol):
    """Interface for pre-flight token count estimation."""

    def count(self, text: str) -> int:
        """Estimate the number of tokens in `text`."""
        ...


class ApproximateTokenizer:
    """A dependency-free token count estimator based on character length.

    Approximates the common rule of thumb that one token is roughly four
    characters of English text.
    """

    def count(self, text: str) -> int:
        """Estimate the token count of `text`.

        Args:
            text: The text to estimate a token count for.

        Returns:
            An approximate, non-negative token count.
        """
        if not text:
            return 0
        estimate = max(1, round(len(text) / _CHARS_PER_TOKEN_ESTIMATE))
        _LOGGER.debug("Estimated %d tokens for %d characters", estimate, len(text))
        return estimate
