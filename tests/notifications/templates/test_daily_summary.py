"""Tests for `DailySummaryTemplate`."""

from __future__ import annotations

from tests.storage.conftest import make_regression_result
from veris.notifications.digest import build_digest
from veris.notifications.templates.daily_summary import DailySummaryTemplate


def test_render_severity_matches_digest() -> None:
    """The message's severity matches the digest's overall_severity exactly."""
    regression = make_regression_result(
        baseline_run_id="a", candidate_run_id="b", overall_severity="CRITICAL"
    )
    digest = build_digest("email_classification", [regression])
    message = DailySummaryTemplate(digest).render()
    assert message.severity == "CRITICAL"


def test_render_includes_counts_and_top_metrics() -> None:
    """summary_fields includes run/regression/improvement counts."""
    digest = build_digest("email_classification", [])
    message = DailySummaryTemplate(digest).render()
    assert message.summary_fields["Runs Evaluated"] == "0"
    assert message.summary_fields["Top Failing Metrics"] == "none"


def test_render_dedup_key_scoped_to_task_and_date() -> None:
    """The dedup key includes task_name and the digest's generation date."""
    digest = build_digest("email_classification", [])
    message = DailySummaryTemplate(digest).render()
    expected_date = digest.generated_at.date().isoformat()
    assert message.metadata["dedup_key"] == f"daily_summary:email_classification:{expected_date}"


def test_render_uses_digest_report_links() -> None:
    """The message's links come directly from the digest's report_links."""
    digest = build_digest(
        "email_classification", [], report_links={"run-1": "https://reports/run-1"}
    )
    message = DailySummaryTemplate(digest).render()
    assert message.links == {"run-1": "https://reports/run-1"}


def test_render_created_at_matches_digest_generated_at() -> None:
    """The message's created_at is the digest's own generated_at, not a new timestamp."""
    digest = build_digest("email_classification", [])
    message = DailySummaryTemplate(digest).render()
    assert message.created_at == digest.generated_at
