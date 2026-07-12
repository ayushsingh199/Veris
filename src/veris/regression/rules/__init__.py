"""Built-in regression rules, self-registered into `rules.registry` on import.

Adding a new rule means adding a module here and importing it below —
`registry.py` and `RegressionEngine` never change.
"""

from __future__ import annotations

from veris.regression.rules.accuracy_drop import AccuracyDropRule
from veris.regression.rules.base import RegressionRule, ThresholdMetricRule
from veris.regression.rules.cost_increase import CostIncreaseRule
from veris.regression.rules.latency_increase import LatencyIncreaseRule
from veris.regression.rules.registry import get_rule_class, list_rules, register_rule
from veris.regression.rules.summary_score_drop import SummaryScoreDropRule
from veris.regression.rules.token_spike import TokenSpikeRule

__all__ = [
    "AccuracyDropRule",
    "CostIncreaseRule",
    "LatencyIncreaseRule",
    "RegressionRule",
    "SummaryScoreDropRule",
    "ThresholdMetricRule",
    "TokenSpikeRule",
    "get_rule_class",
    "list_rules",
    "register_rule",
]
