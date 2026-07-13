"""Tests for `build_digest`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from tests.notifications.conftest import make_drift_result
from tests.storage.conftest import make_regression_result
from veris.notifications.digest import NotificationDigest, build_digest


def test_digest_of_empty_comparisons_is_all_pass() -> None:
    """An empty comparison list yields a zeroed-out, PASS digest."""
    digest = build_digest("email_classification", [])
    assert digest.runs_evaluated == 0
    assert digest.regressions_detected == 0
    assert digest.overall_severity == "PASS"
    assert digest.trend_summary == "No comparisons available for this period."


def test_digest_counts_regressions_and_improvements() -> None:
    """Regressions and improvements are counted independently across comparisons."""
    regressed = make_regression_result(
        baseline_run_id="a", candidate_run_id="b", overall_severity="CRITICAL"
    )
    passed = make_regression_result(
        baseline_run_id="c", candidate_run_id="d", overall_severity="PASS"
    )
    passed = passed.model_copy(
        update={
            "comparison": passed.comparison.model_copy(
                update={"new_failures": [], "resolved_failures": ["rec-1"]}
            )
        }
    )

    digest = build_digest("email_classification", [regressed, passed])
    assert digest.runs_evaluated == 2
    assert digest.regressions_detected == 1
    assert digest.improvements_detected == 1
    assert digest.overall_severity == "CRITICAL"


def test_digest_top_failing_metrics_ranks_by_frequency() -> None:
    """top_failing_metrics ranks metric names by how often their rule failed."""
    from veris.regression.reports import RuleResult

    result = make_regression_result(
        baseline_run_id="a", candidate_run_id="b", overall_severity="WARNING"
    )
    result = result.model_copy(
        update={
            "rule_results": [
                RuleResult(
                    rule_name="accuracy_drop",
                    severity="WARNING",
                    passed=False,
                    message="dropped",
                    details={"metric_name": "accuracy"},
                ),
                RuleResult(
                    rule_name="latency_increase", severity="PASS", passed=True, message="ok"
                ),
            ]
        }
    )

    digest = build_digest("email_classification", [result, result])
    assert digest.top_failing_metrics == ["accuracy"]


def test_digest_trend_summary_flags_degrading_drift() -> None:
    """A degrading DriftResult drives the trend summary, even with no comparisons."""
    drift = make_drift_result(metric_name="accuracy", is_degrading=True)
    digest = build_digest("email_classification", [], drift_results=[drift])
    assert "accuracy" in digest.trend_summary


def test_digest_includes_report_links() -> None:
    """report_links pass through unchanged."""
    digest = build_digest(
        "email_classification", [], report_links={"run-1": "https://reports/run-1"}
    )
    assert digest.report_links == {"run-1": "https://reports/run-1"}


def test_digest_trend_summary_when_all_comparisons_pass() -> None:
    """With no degrading drift and every comparison PASS, the trend summary says so."""
    passing = make_regression_result(
        baseline_run_id="a", candidate_run_id="b", overall_severity="PASS"
    )
    digest = build_digest("email_classification", [passing])
    assert digest.trend_summary == "All comparisons passed; no regressions detected."


def test_notification_digest_rejects_blank_task_name() -> None:
    """NotificationDigest itself rejects a blank task_name, independent of build_digest()."""
    with pytest.raises(ValidationError):
        NotificationDigest(
            generated_at=datetime.now(UTC),
            task_name="   ",
            runs_evaluated=0,
            regressions_detected=0,
            improvements_detected=0,
            overall_severity="PASS",
            trend_summary="x",
        )
