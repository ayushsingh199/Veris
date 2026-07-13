"""`AlertPolicy`: the interface every alerting rule implements, plus its shared context/output.

Mirrors `RegressionRule` from Phase 6 exactly: `AlertContext` bundles
everything a policy *might* need (a run's metadata, an optional
regression comparison, an optional drift analysis); each policy reads
only the slice it cares about and returns `AlertDecision(should_alert=False,
severity="PASS", ...)` when its required data isn't present — never a crash.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.notifications.drift.models import DriftResult
from veris.regression.models import RunMetadata
from veris.regression.reports import RegressionResult
from veris.regression.rules.base import MetricDirection
from veris.regression.severity import list_severities

_LOGGER = logging.getLogger(__name__)


class AlertContext(BaseModel):
    """Everything an `AlertPolicy` might need to decide whether to alert."""

    model_config = ConfigDict(frozen=True)

    run_metadata: RunMetadata = Field(..., description="The run being evaluated for alerting.")
    regression: RegressionResult | None = Field(
        default=None, description="A baseline-vs-candidate comparison for this run, if any."
    )
    drift: DriftResult | None = Field(
        default=None, description="A windowed trend analysis for this run's task, if any."
    )


class AlertDecision(BaseModel):
    """One policy's structured verdict."""

    model_config = ConfigDict(frozen=True)

    policy_name: str = Field(..., description="The deciding policy's registered name.")
    should_alert: bool = Field(
        ..., description="Whether this policy considers the run alert-worthy."
    )
    severity: str = Field(..., description="A registered severity name, e.g. 'WARNING'.")
    reason: str = Field(..., description="A human-readable explanation of the decision.")
    details: dict[str, Any] = Field(
        default_factory=dict, description="Policy-specific supporting data."
    )

    @field_validator("policy_name", "reason")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank policy_name or reason.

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
    def _validate_severity(cls, value: str) -> str:
        """Ensure severity is a registered value.

        Args:
            value: The raw `severity` field value.

        Returns:
            The validated severity name.

        Raises:
            ValueError: If the value is not a registered severity.
        """
        known = list_severities()
        if value not in known:
            raise ValueError(f"severity must be one of {known}, got {value!r}")
        return value


def validate_severity_name(value: str) -> str:
    """Ensure a severity name is registered, for use in policy constructors.

    Args:
        value: The candidate severity name.

    Returns:
        The validated severity name.

    Raises:
        ValueError: If the value is not a registered severity.
    """
    known = list_severities()
    if value not in known:
        raise ValueError(f"severity must be one of {known}, got {value!r}")
    return value


class AlertPolicy(ABC):
    """A single alerting rule: context in, a structured decision out."""

    name: str

    @abstractmethod
    def evaluate(self, context: AlertContext) -> AlertDecision:
        """Decide whether `context` warrants an alert.

        Args:
            context: The run (and optional regression/drift) data to evaluate.

        Returns:
            An `AlertDecision`. Policies whose required data is absent
            from `context` return `should_alert=False, severity="PASS"`
            rather than raising.
        """


class AbsoluteMetricThresholdPolicy(AlertPolicy):
    """Flags a run whose own metric value (not a comparison) crosses a warning/critical threshold.

    The threshold counterpart to `ThresholdMetricRule` (Phase 6): that
    rule compares a metric's *change* between two runs; this policy
    compares a single run's *absolute* value — used by
    `LatencyAlertPolicy` and `CostAlertPolicy`.
    """

    def __init__(
        self,
        *,
        metric_name: str,
        direction: MetricDirection,
        warning_threshold: float,
        critical_threshold: float,
    ) -> None:
        """Initialize the policy.

        Args:
            metric_name: Which key in `RunMetadata.metric_values` to check.
            direction: `'increase_is_bad'` alerts when the value rises
                past a threshold; `'decrease_is_bad'` alerts when it falls
                below one.
            warning_threshold: The value that triggers WARNING.
            critical_threshold: The value that triggers CRITICAL.

        Raises:
            ValueError: If either threshold is negative, or critical is
                less strict than warning.
        """
        if warning_threshold < 0 or critical_threshold < 0:
            raise ValueError("thresholds must not be negative")
        is_critical_stricter = (
            critical_threshold >= warning_threshold
            if direction == "increase_is_bad"
            else critical_threshold <= warning_threshold
        )
        if not is_critical_stricter:
            raise ValueError("critical_threshold must be at least as strict as warning_threshold")
        self._metric_name = metric_name
        self._direction = direction
        self._warning_threshold = warning_threshold
        self._critical_threshold = critical_threshold

    def evaluate(self, context: AlertContext) -> AlertDecision:
        """Compare this policy's metric value against its configured thresholds.

        Args:
            context: The context to evaluate.

        Returns:
            An `AlertDecision`; `should_alert=False` if the metric isn't
            present on `context.run_metadata`.
        """
        value = context.run_metadata.metric_values.get(self._metric_name)
        if value is None:
            _LOGGER.debug("Metric '%s' not available; skipping", self._metric_name)
            return AlertDecision(
                policy_name=self.name,
                should_alert=False,
                severity="PASS",
                reason=f"metric '{self._metric_name}' not available",
            )

        if self._direction == "increase_is_bad":
            is_critical = value >= self._critical_threshold
            is_warning = value >= self._warning_threshold
        else:
            is_critical = value <= self._critical_threshold
            is_warning = value <= self._warning_threshold

        severity = "CRITICAL" if is_critical else "WARNING" if is_warning else "PASS"
        reason = (
            f"{self._metric_name}={value:.4f} (warning={self._warning_threshold:.4f}, "
            f"critical={self._critical_threshold:.4f})"
        )
        if severity != "PASS":
            _LOGGER.info("%s fired: %s", self.name, reason)
        return AlertDecision(
            policy_name=self.name,
            should_alert=severity != "PASS",
            severity=severity,
            reason=reason,
            details={"metric_name": self._metric_name, "value": value},
        )
