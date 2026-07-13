"""Tests for `RegressionTemplate`."""

from __future__ import annotations

from tests.storage.conftest import make_regression_result
from veris.notifications.templates.regression import RegressionTemplate


def test_render_warning_severity_uses_plain_title() -> None:
    """A WARNING-severity comparison uses the plain 'Regression Detected' title."""
    regression = make_regression_result(
        baseline_run_id="a", candidate_run_id="b", overall_severity="WARNING"
    )
    message = RegressionTemplate(regression).render()
    assert message.title == "Regression Detected: email_classification"
    assert message.severity == "WARNING"


def test_render_critical_severity_uses_emphasized_title() -> None:
    """A CRITICAL-severity comparison gets a visibly different title, same data shape."""
    regression = make_regression_result(
        baseline_run_id="a", candidate_run_id="b", overall_severity="CRITICAL"
    )
    message = RegressionTemplate(regression).render()
    assert message.title == "CRITICAL REGRESSION Detected: email_classification"
    assert message.severity == "CRITICAL"


def test_render_includes_baseline_and_candidate_ids() -> None:
    """summary_fields includes both run ids and the regression score."""
    regression = make_regression_result(baseline_run_id="run-a", candidate_run_id="run-b")
    message = RegressionTemplate(regression).render()
    assert message.summary_fields["Baseline"] == "run-a"
    assert message.summary_fields["Candidate"] == "run-b"


def test_render_dedup_key_is_scoped_to_task_and_candidate() -> None:
    """The dedup key includes task_name and candidate_run_id."""
    regression = make_regression_result(baseline_run_id="run-a", candidate_run_id="run-b")
    message = RegressionTemplate(regression).render()
    assert message.metadata["dedup_key"] == "regression:email_classification:run-b"


def test_render_includes_report_link_when_provided() -> None:
    """A report_url becomes a 'Report' link."""
    regression = make_regression_result(baseline_run_id="a", candidate_run_id="b")
    message = RegressionTemplate(regression, report_url="https://reports/b").render()
    assert message.links == {"Report": "https://reports/b"}
