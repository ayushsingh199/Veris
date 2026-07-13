"""`NotificationDigest`: a periodic summary replacing one notification per regression.

`build_digest()` folds a task's recent `RegressionResult`s (and, if
available, the latest `DriftResult`) into one digest — the anti-spam
mechanism for *volume* (many regressions -> one message), complementary
to `Deduplicator` (Part F), which prevents *repeats* of the same alert.
"""

from __future__ import annotations

import logging
from collections import Counter
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.notifications.drift.models import DriftResult
from veris.regression.reports import RegressionResult
from veris.regression.severity import combine_severities

_LOGGER = logging.getLogger(__name__)
_TOP_FAILING_METRICS_LIMIT = 5


class NotificationDigest(BaseModel):
    """A rolled-up summary of a task's recent comparisons, for one periodic notification."""

    model_config = ConfigDict(frozen=True)

    generated_at: datetime = Field(..., description="When this digest was built.")
    task_name: str = Field(..., description="The task this digest summarizes.")
    runs_evaluated: int = Field(..., description="How many comparisons this digest covers.")
    regressions_detected: int = Field(
        ..., description="Comparisons with at least one new failure or non-PASS severity."
    )
    improvements_detected: int = Field(
        ..., description="Comparisons with at least one resolved failure and no new ones."
    )
    overall_severity: str = Field(
        ..., description="The worst severity among all covered comparisons."
    )
    top_failing_metrics: list[str] = Field(
        default_factory=list, description="Metric names that regressed most often, worst first."
    )
    report_links: dict[str, str] = Field(
        default_factory=dict,
        description="run_id -> report URL, for every covered comparison that has one.",
    )
    trend_summary: str = Field(
        ..., description="A short human-readable summary of the overall trend."
    )

    @field_validator("task_name", "trend_summary")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank task_name or trend_summary.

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


def build_digest(
    task_name: str,
    comparisons: list[RegressionResult],
    *,
    drift_results: list[DriftResult] | None = None,
    report_links: dict[str, str] | None = None,
) -> NotificationDigest:
    """Build a `NotificationDigest` from a task's recent comparisons.

    Args:
        task_name: The task these comparisons belong to.
        comparisons: Recent `RegressionResult`s for this task.
        drift_results: Recent drift analyses for this task, if any, used
            to enrich the trend summary.
        report_links: run_id -> report URL for comparisons that have one.

    Returns:
        The populated `NotificationDigest`. `runs_evaluated` is `0` and
        `overall_severity` is `'PASS'` when `comparisons` is empty.
    """
    regressions = sum(
        1
        for result in comparisons
        if result.comparison.new_failures or result.summary.overall_severity != "PASS"
    )
    improvements = sum(
        1
        for result in comparisons
        if result.comparison.resolved_failures and not result.comparison.new_failures
    )
    overall_severity = combine_severities(
        [result.summary.overall_severity for result in comparisons]
    )
    top_failing_metrics = _top_failing_metrics(comparisons)
    trend_summary = _build_trend_summary(comparisons, drift_results or [])

    digest = NotificationDigest(
        generated_at=datetime.now(UTC),
        task_name=task_name,
        runs_evaluated=len(comparisons),
        regressions_detected=regressions,
        improvements_detected=improvements,
        overall_severity=overall_severity,
        top_failing_metrics=top_failing_metrics,
        report_links=report_links or {},
        trend_summary=trend_summary,
    )
    _LOGGER.info(
        "Built digest: task=%s runs=%d regressions=%d severity=%s",
        task_name,
        digest.runs_evaluated,
        digest.regressions_detected,
        digest.overall_severity,
    )
    return digest


def _top_failing_metrics(comparisons: list[RegressionResult]) -> list[str]:
    """Rank metric names by how often they regressed across `comparisons`.

    Args:
        comparisons: The comparisons to inspect.

    Returns:
        Up to `_TOP_FAILING_METRICS_LIMIT` metric names, most-regressed first.
    """
    counts: Counter[str] = Counter()
    for result in comparisons:
        for rule_result in result.rule_results:
            if not rule_result.passed:
                metric_name = rule_result.details.get("metric_name") or rule_result.rule_name
                counts[str(metric_name)] += 1
    return [name for name, _ in counts.most_common(_TOP_FAILING_METRICS_LIMIT)]


def _build_trend_summary(
    comparisons: list[RegressionResult], drift_results: list[DriftResult]
) -> str:
    """Build a short human-readable trend summary.

    Args:
        comparisons: The comparisons covered by this digest.
        drift_results: Recent drift analyses for the same task, if any.

    Returns:
        A one-sentence summary; falls back to a generic message if there's
        nothing notable to report.
    """
    degrading = [d for d in drift_results if d.is_degrading]
    if degrading:
        names = ", ".join(sorted({d.metric_name for d in degrading}))
        return f"Gradual degradation detected in: {names}."
    if not comparisons:
        return "No comparisons available for this period."
    if all(result.summary.overall_severity == "PASS" for result in comparisons):
        return "All comparisons passed; no regressions detected."
    return f"{len(comparisons)} comparison(s) reviewed with at least one non-PASS outcome."
