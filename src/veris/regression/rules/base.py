"""Abstract regression rule interface, plus a shared threshold-comparison base.

`ThresholdMetricRule` exists because all five built-in rules are the same
shape — "compare one metric to baseline, flag it if it moved the wrong way
past a threshold" — and five independent copies of that comparison logic
would be the actual duplication problem, not this one shared base class.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Literal

from veris.regression.reports import RuleResult
from veris.regression.results import RunComparison
from veris.regression.severity import combine_severities

_LOGGER = logging.getLogger(__name__)

MetricDirection = Literal["increase_is_bad", "decrease_is_bad"]


class RegressionRule(ABC):
    """A pluggable rule that evaluates a `RunComparison` and returns a structured result."""

    name: str

    @abstractmethod
    def evaluate(self, comparison: RunComparison) -> RuleResult:
        """Evaluate this rule against a run comparison.

        Args:
            comparison: The baseline-vs-candidate diff to evaluate.

        Returns:
            A `RuleResult` describing whether this rule passed and why.
        """


class ThresholdMetricRule(RegressionRule):
    """Flags a metric that moved past a warning/critical threshold in the bad direction."""

    def __init__(
        self,
        *,
        metric_name: str,
        direction: MetricDirection,
        warning_threshold: float,
        critical_threshold: float,
    ) -> None:
        """Initialize the rule.

        Args:
            metric_name: Which metric in `RunComparison.metric_deltas` to check.
            direction: Whether an increase or a decrease in the metric is bad.
            warning_threshold: The minimum "bad" change that triggers WARNING.
            critical_threshold: The minimum "bad" change that triggers CRITICAL.

        Raises:
            ValueError: If either threshold is negative, or critical is
                smaller than warning.
        """
        if warning_threshold < 0 or critical_threshold < 0:
            raise ValueError("thresholds must not be negative")
        if critical_threshold < warning_threshold:
            raise ValueError("critical_threshold must be >= warning_threshold")
        self._metric_name = metric_name
        self._direction = direction
        self._warning_threshold = warning_threshold
        self._critical_threshold = critical_threshold

    def evaluate(self, comparison: RunComparison) -> RuleResult:
        """Compare this rule's metric against its configured thresholds.

        Args:
            comparison: The baseline-vs-candidate diff to evaluate.

        Returns:
            A `RuleResult`; severity is `'PASS'` if the metric isn't present
            in both runs or didn't move past `warning_threshold`.
        """
        delta = comparison.metric_deltas.get(self._metric_name)
        if delta is None:
            _LOGGER.info("Metric '%s' not present in both runs; rule passes", self._metric_name)
            return RuleResult(
                rule_name=self.name,
                severity="PASS",
                passed=True,
                message=f"metric '{self._metric_name}' not present in both runs",
                details={},
            )

        change = delta.candidate_value - delta.baseline_value
        bad_change = change if self._direction == "increase_is_bad" else -change

        if bad_change >= self._critical_threshold:
            severity = "CRITICAL"
        elif bad_change >= self._warning_threshold:
            severity = "WARNING"
        else:
            severity = "PASS"
        passed = combine_severities([severity, "PASS"]) == "PASS"

        message = (
            f"{self._metric_name}: baseline={delta.baseline_value:.4f} "
            f"candidate={delta.candidate_value:.4f} change={change:+.4f}"
        )
        _LOGGER.info("Rule '%s' evaluated: severity=%s %s", self.name, severity, message)
        return RuleResult(
            rule_name=self.name,
            severity=severity,
            passed=passed,
            message=message,
            details={
                "baseline_value": delta.baseline_value,
                "candidate_value": delta.candidate_value,
                "change": change,
            },
        )
