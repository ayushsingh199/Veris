"""Cost calculation for LLM usage.

Pricing values are always sourced from `LLMSettings` (environment-driven)
and passed in explicitly — never hardcoded inside client or classifier
business logic.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from veris.llm.config import LLMSettings

_LOGGER = logging.getLogger(__name__)

_TOKENS_PER_PRICING_UNIT = 1000


@dataclass(frozen=True)
class ModelPricing:
    """USD price per 1,000 tokens for a given model."""

    input_per_1k: float
    output_per_1k: float


def pricing_from_settings(settings: LLMSettings) -> ModelPricing:
    """Build a `ModelPricing` from configured LLM settings.

    Args:
        settings: LLM settings containing configured per-1k token prices.

    Returns:
        A `ModelPricing` reflecting the currently configured prices.
    """
    return ModelPricing(
        input_per_1k=settings.pricing_input_per_1k,
        output_per_1k=settings.pricing_output_per_1k,
    )


def calculate_cost(input_tokens: int, output_tokens: int, pricing: ModelPricing) -> float:
    """Calculate the estimated USD cost of a completion.

    Args:
        input_tokens: Number of prompt tokens consumed.
        output_tokens: Number of completion tokens generated.
        pricing: Per-1,000-token pricing to apply.

    Returns:
        The estimated cost in USD.

    Raises:
        ValueError: If either token count is negative.
    """
    if input_tokens < 0 or output_tokens < 0:
        _LOGGER.error(
            "Negative token count passed to calculate_cost: input=%d output=%d",
            input_tokens,
            output_tokens,
        )
        raise ValueError("token counts must not be negative")

    cost = (input_tokens / _TOKENS_PER_PRICING_UNIT) * pricing.input_per_1k + (
        output_tokens / _TOKENS_PER_PRICING_UNIT
    ) * pricing.output_per_1k
    _LOGGER.debug(
        "Calculated cost=%.6f for input_tokens=%d output_tokens=%d",
        cost,
        input_tokens,
        output_tokens,
    )
    return cost
