"""Tests for EmailInput, ClassificationSchema, and ClassificationResult."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from veris.llm.models import ClassificationResult, ClassificationSchema, EmailInput


def _result_kwargs(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "category": "billing",
        "summary": "A billing dispute.",
        "model_name": "gpt-4o-mini",
        "prompt_version": "v1",
        "latency_ms": 250.0,
        "input_tokens": 100,
        "output_tokens": 20,
        "total_tokens": 120,
        "estimated_cost": 0.000027,
        "timestamp": datetime(2026, 1, 1, tzinfo=UTC),
    }
    data.update(overrides)
    return data


def test_email_input_accepts_valid_text() -> None:
    """A non-blank email body is accepted."""
    email = EmailInput(email_text="I was charged twice.")

    assert email.email_text == "I was charged twice."


@pytest.mark.parametrize("text", ["", "   ", "\n\t"])
def test_email_input_rejects_blank_text(text: str) -> None:
    """Blank or whitespace-only email bodies are rejected."""
    with pytest.raises(ValidationError):
        EmailInput(email_text=text)


def test_classification_schema_accepts_valid_category() -> None:
    """A supported category and non-blank summary are accepted."""
    schema = ClassificationSchema(category="technical", summary="App crashes on load.")

    assert schema.category == "technical"


@pytest.mark.parametrize("category", ["invoice", "spam", "BILLING", ""])
def test_classification_schema_rejects_invalid_category(category: str) -> None:
    """Categories outside the supported set are rejected."""
    with pytest.raises(ValidationError):
        ClassificationSchema(category=category, summary="A summary.")


def test_classification_schema_rejects_blank_summary() -> None:
    """A blank summary is rejected."""
    with pytest.raises(ValidationError):
        ClassificationSchema(category="billing", summary="   ")


def test_classification_result_parses_with_valid_data() -> None:
    """A fully valid mapping parses into a ClassificationResult."""
    result = ClassificationResult.model_validate(_result_kwargs())

    assert result.category == "billing"
    assert result.total_tokens == 120


def test_classification_result_rejects_invalid_category() -> None:
    """An unsupported category is rejected."""
    with pytest.raises(ValidationError):
        ClassificationResult.model_validate(_result_kwargs(category="unknown"))


def test_classification_result_rejects_naive_timestamp() -> None:
    """A timezone-naive timestamp is rejected."""
    with pytest.raises(ValidationError):
        ClassificationResult.model_validate(_result_kwargs(timestamp=datetime(2026, 1, 1)))


@pytest.mark.parametrize(
    "field", ["latency_ms", "input_tokens", "output_tokens", "total_tokens", "estimated_cost"]
)
def test_classification_result_rejects_negative_values(field: str) -> None:
    """Negative telemetry values are rejected."""
    with pytest.raises(ValidationError):
        ClassificationResult.model_validate(_result_kwargs(**{field: -1}))


def test_classification_result_rejects_total_tokens_mismatch() -> None:
    """total_tokens must equal input_tokens + output_tokens."""
    with pytest.raises(ValidationError, match="total_tokens"):
        ClassificationResult.model_validate(_result_kwargs(total_tokens=999))


def test_classification_result_is_immutable() -> None:
    """ClassificationResult instances cannot be mutated after construction."""
    result = ClassificationResult.model_validate(_result_kwargs())

    with pytest.raises(ValidationError):
        result.category = "technical"  # type: ignore[misc]
