"""Rule: flags a spike in total token usage."""

from __future__ import annotations

from veris.regression.rules.base import ThresholdMetricRule
from veris.regression.rules.registry import register_rule


class TokenSpikeRule(ThresholdMetricRule):
    """Flags the candidate run if token usage spiked past a threshold vs. the baseline."""

    name = "token_spike"

    def __init__(
        self,
        *,
        metric_name: str = "token_usage",
        warning_threshold: float = 1000.0,
        critical_threshold: float = 5000.0,
    ) -> None:
        """Initialize the rule.

        Args:
            metric_name: Which metric to check. Defaults to 'token_usage'.
            warning_threshold: Minimum total-token increase that triggers WARNING.
            critical_threshold: Minimum total-token increase that triggers CRITICAL.
        """
        super().__init__(
            metric_name=metric_name,
            direction="increase_is_bad",
            warning_threshold=warning_threshold,
            critical_threshold=critical_threshold,
        )


register_rule("token_spike", TokenSpikeRule)
