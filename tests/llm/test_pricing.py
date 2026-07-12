"""Tests for cost calculation."""

from __future__ import annotations

import pytest

from veris.llm.config import LLMSettings
from veris.llm.pricing import ModelPricing, calculate_cost, pricing_from_settings


def test_calculate_cost_applies_per_1k_pricing() -> None:
    """Cost is computed proportionally to tokens per 1,000."""
    pricing = ModelPricing(input_per_1k=0.001, output_per_1k=0.002)

    cost = calculate_cost(input_tokens=1000, output_tokens=500, pricing=pricing)

    assert cost == pytest.approx(0.001 + 0.001)


def test_calculate_cost_with_zero_tokens_is_zero() -> None:
    """Zero tokens produce zero cost."""
    pricing = ModelPricing(input_per_1k=0.001, output_per_1k=0.002)

    assert calculate_cost(0, 0, pricing) == 0.0


@pytest.mark.parametrize(("input_tokens", "output_tokens"), [(-1, 0), (0, -1), (-5, -5)])
def test_calculate_cost_rejects_negative_tokens(input_tokens: int, output_tokens: int) -> None:
    """Negative token counts are rejected."""
    pricing = ModelPricing(input_per_1k=0.001, output_per_1k=0.002)

    with pytest.raises(ValueError, match="negative"):
        calculate_cost(input_tokens, output_tokens, pricing)


def test_pricing_from_settings_reflects_configured_values() -> None:
    """pricing_from_settings pulls prices directly from LLMSettings."""
    settings = LLMSettings(_env_file=None, pricing_input_per_1k=0.01, pricing_output_per_1k=0.02)

    pricing = pricing_from_settings(settings)

    assert pricing.input_per_1k == 0.01
    assert pricing.output_per_1k == 0.02
