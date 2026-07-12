"""Domain models for email classification.

`ClassificationSchema` is the thin shape the LLM itself must produce (used
as a structured-output response format). `ClassificationResult` is the rich
result the classifier returns to callers: the LLM's output enriched with
provenance (model, prompt version) and telemetry (tokens, cost, latency).
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

Category = Literal["billing", "technical", "account", "general"]


class EmailInput(BaseModel):
    """A customer support email submitted for classification."""

    model_config = ConfigDict(frozen=True)

    email_text: str = Field(..., description="The raw email body to classify.")

    @field_validator("email_text")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject an email body that is empty or whitespace-only.

        Args:
            value: The raw `email_text` field value.

        Returns:
            The validated, unmodified value.

        Raises:
            ValueError: If the value is empty or whitespace-only.
        """
        if not value.strip():
            raise ValueError("email_text must not be blank")
        return value


class ClassificationSchema(BaseModel):
    """The structured output an LLM must produce to classify an email.

    This is intentionally minimal — it is passed to `LLMClient` as the
    response schema, so it contains only what the model itself generates.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    category: Category = Field(..., description="The predicted email category.")
    summary: str = Field(..., description="A one- or two-sentence summary of the email.")

    @field_validator("summary")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank summary.

        Args:
            value: The raw `summary` field value.

        Returns:
            The validated, unmodified value.

        Raises:
            ValueError: If the value is empty or whitespace-only.
        """
        if not value.strip():
            raise ValueError("summary must not be blank")
        return value


class ClassificationResult(BaseModel):
    """The full result of classifying a customer support email.

    Combines the LLM's classification (`category`, `summary`) with
    provenance and telemetry captured by `CustomerSupportClassifier`.
    """

    model_config = ConfigDict(frozen=True)

    category: Category = Field(..., description="The predicted email category.")
    summary: str = Field(..., description="A one- or two-sentence summary of the email.")
    model_name: str = Field(..., description="The LLM model that produced this classification.")
    prompt_version: str = Field(..., description="The prompt version used, e.g. 'v2'.")
    latency_ms: float = Field(..., description="Total end-to-end latency in milliseconds.")
    input_tokens: int = Field(..., description="Prompt tokens consumed, per the provider's usage.")
    output_tokens: int = Field(..., description="Completion tokens generated.")
    total_tokens: int = Field(..., description="input_tokens + output_tokens.")
    estimated_cost: float = Field(..., description="Estimated cost in USD for this request.")
    timestamp: datetime = Field(..., description="Timezone-aware time the result was produced.")

    @field_validator("timestamp")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Ensure the result timestamp is timezone-aware.

        Args:
            value: The parsed `timestamp` datetime.

        Returns:
            The validated datetime, unmodified.

        Raises:
            ValueError: If the datetime has no UTC offset (naive timestamp).
        """
        if value.tzinfo is None:
            raise ValueError("timestamp must be timezone-aware (include a UTC offset)")
        return value

    @field_validator("latency_ms", "input_tokens", "output_tokens", "total_tokens")
    @classmethod
    def _reject_negative(cls, value: float) -> float:
        """Reject negative telemetry values.

        Args:
            value: The raw numeric field value.

        Returns:
            The validated, unmodified value.

        Raises:
            ValueError: If the value is negative.
        """
        if value < 0:
            raise ValueError("value must not be negative")
        return value

    @field_validator("estimated_cost")
    @classmethod
    def _reject_negative_cost(cls, value: float) -> float:
        """Reject a negative estimated cost.

        Args:
            value: The raw `estimated_cost` field value.

        Returns:
            The validated, unmodified value.

        Raises:
            ValueError: If the value is negative.
        """
        if value < 0:
            raise ValueError("estimated_cost must not be negative")
        return value

    @field_validator("total_tokens")
    @classmethod
    def _validate_total_matches_parts(cls, value: int, info: ValidationInfo) -> int:
        """Ensure total_tokens equals input_tokens + output_tokens.

        Args:
            value: The raw `total_tokens` field value.
            info: Pydantic validation context, used to read sibling fields.

        Returns:
            The validated `total_tokens` value.

        Raises:
            ValueError: If it does not equal the sum of input and output tokens.
        """
        input_tokens = info.data.get("input_tokens")
        output_tokens = info.data.get("output_tokens")
        if input_tokens is not None and output_tokens is not None:
            expected = input_tokens + output_tokens
            if value != expected:
                raise ValueError(
                    f"total_tokens ({value}) must equal input_tokens + output_tokens ({expected})"
                )
        return value
