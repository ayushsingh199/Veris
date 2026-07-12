"""Reporting models: the output of running regression rules over a `RunComparison`."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.regression.results import RunComparison
from veris.regression.severity import list_severities


def _validate_severity(value: str) -> str:
    """Ensure a severity name is registered.

    Args:
        value: The raw severity field value.

    Returns:
        The validated severity name.

    Raises:
        ValueError: If the value is not a registered severity.
    """
    known = list_severities()
    if value not in known:
        raise ValueError(f"severity must be one of {known}, got {value!r}")
    return value


class RuleResult(BaseModel):
    """The structured result of evaluating one `RegressionRule`."""

    model_config = ConfigDict(frozen=True)

    rule_name: str = Field(..., description="The rule's registered name.")
    severity: str = Field(..., description="The rule's outcome severity, e.g. 'PASS'.")
    passed: bool = Field(
        ..., description="Whether the rule considers this a regression-free result."
    )
    message: str = Field(..., description="A human-readable explanation of the outcome.")
    details: dict[str, Any] = Field(
        default_factory=dict, description="Rule-specific supporting data."
    )

    @field_validator("rule_name", "message")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank rule_name or message.

        Args:
            value: The raw field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("field must not be blank")
        return value

    @field_validator("severity")
    @classmethod
    def _validate_severity_field(cls, value: str) -> str:
        """Ensure severity is a registered value.

        Args:
            value: The raw `severity` field value.

        Returns:
            The validated severity name.
        """
        return _validate_severity(value)


class RegressionSummary(BaseModel):
    """Aggregate outcome of one baseline-vs-candidate comparison."""

    model_config = ConfigDict(frozen=True)

    baseline_run_id: str = Field(..., description="The baseline run's id.")
    candidate_run_id: str = Field(..., description="The candidate run's id.")
    task_name: str = Field(..., description="The task both runs belong to.")
    overall_severity: str = Field(..., description="The most severe outcome across all rules.")
    rules_passed: int = Field(..., description="Number of rules that passed.")
    rules_failed: int = Field(..., description="Number of rules that did not pass.")
    overall_regression_score: float = Field(
        ..., description="Fraction of records that newly failed."
    )
    compared_at: datetime = Field(..., description="When the comparison was performed.")

    @field_validator("baseline_run_id", "candidate_run_id", "task_name")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank identifier field.

        Args:
            value: The raw field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("field must not be blank")
        return value

    @field_validator("overall_severity")
    @classmethod
    def _validate_severity_field(cls, value: str) -> str:
        """Ensure overall_severity is a registered value.

        Args:
            value: The raw `overall_severity` field value.

        Returns:
            The validated severity name.
        """
        return _validate_severity(value)

    @field_validator("rules_passed", "rules_failed")
    @classmethod
    def _reject_negative(cls, value: int) -> int:
        """Reject a negative rule count.

        Args:
            value: The raw count field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is negative.
        """
        if value < 0:
            raise ValueError("value must not be negative")
        return value

    @field_validator("compared_at")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Ensure the timestamp is timezone-aware.

        Args:
            value: The parsed `compared_at` datetime.

        Returns:
            The validated datetime, unmodified.

        Raises:
            ValueError: If the datetime has no UTC offset (naive timestamp).
        """
        if value.tzinfo is None:
            raise ValueError("compared_at must be timezone-aware (include a UTC offset)")
        return value


class RegressionResult(BaseModel):
    """The complete output of a `RegressionEngine.compare()` call."""

    model_config = ConfigDict(frozen=True)

    comparison: RunComparison = Field(..., description="The full baseline-vs-candidate diff.")
    rule_results: list[RuleResult] = Field(
        default_factory=list, description="Results for every rule that evaluated successfully."
    )
    summary: RegressionSummary = Field(..., description="Aggregate outcome across all rules.")


class ComparisonManifest(BaseModel):
    """Describes where a persisted comparison's artifacts would be found.

    Modeled now so `ComparisonRepository` implementations have a concrete
    return type to work with; no concrete persistence exists yet (see
    `veris.regression.repository`).
    """

    model_config = ConfigDict(frozen=True)

    comparison_id: str = Field(..., description="Unique identifier for this comparison.")
    baseline_run_id: str = Field(..., description="The baseline run's id.")
    candidate_run_id: str = Field(..., description="The candidate run's id.")
    comparison_dir: str = Field(
        ..., description="Directory the comparison's artifacts are stored in."
    )
    files: dict[str, str] = Field(
        default_factory=dict,
        description="Logical name -> filename, mirroring ArtifactManifest.files.",
    )
    created_at: datetime = Field(..., description="When the manifest was written.")

    @field_validator("comparison_id", "baseline_run_id", "candidate_run_id", "comparison_dir")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank identifier field.

        Args:
            value: The raw field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("field must not be blank")
        return value
