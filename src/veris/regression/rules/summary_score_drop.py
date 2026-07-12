"""Rule: flags a drop in LLM-judged summary quality."""

from __future__ import annotations

from veris.regression.rules.base import ThresholdMetricRule
from veris.regression.rules.registry import register_rule


class SummaryScoreDropRule(ThresholdMetricRule):
    """Flags the candidate run if summary_judge score dropped past a threshold."""

    name = "summary_score_drop"

    def __init__(
        self,
        *,
        metric_name: str = "summary_judge",
        warning_threshold: float = 0.05,
        critical_threshold: float = 0.15,
    ) -> None:
        """Initialize the rule.

        Args:
            metric_name: Which metric to check. Defaults to 'summary_judge'.
            warning_threshold: Minimum score drop (on the metric's [0, 1]
                scale) that triggers WARNING.
            critical_threshold: Minimum score drop that triggers CRITICAL.
        """
        super().__init__(
            metric_name=metric_name,
            direction="decrease_is_bad",
            warning_threshold=warning_threshold,
            critical_threshold=critical_threshold,
        )


register_rule("summary_score_drop", SummaryScoreDropRule)
