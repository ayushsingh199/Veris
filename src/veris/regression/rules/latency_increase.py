"""Rule: flags an increase in average latency."""

from __future__ import annotations

from veris.regression.rules.base import ThresholdMetricRule
from veris.regression.rules.registry import register_rule


class LatencyIncreaseRule(ThresholdMetricRule):
    """Flags the candidate run if latency increased past a threshold vs. the baseline."""

    name = "latency_increase"

    def __init__(
        self,
        *,
        metric_name: str = "latency",
        warning_threshold: float = 200.0,
        critical_threshold: float = 1000.0,
    ) -> None:
        """Initialize the rule.

        Args:
            metric_name: Which metric to check. Defaults to 'latency'.
            warning_threshold: Minimum latency increase, in milliseconds,
                that triggers WARNING.
            critical_threshold: Minimum latency increase, in milliseconds,
                that triggers CRITICAL.
        """
        super().__init__(
            metric_name=metric_name,
            direction="increase_is_bad",
            warning_threshold=warning_threshold,
            critical_threshold=critical_threshold,
        )


register_rule("latency_increase", LatencyIncreaseRule)
