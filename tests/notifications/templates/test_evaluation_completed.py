"""Tests for `EvaluationCompletedTemplate`."""

from __future__ import annotations

from datetime import UTC, datetime

from veris.evaluation.results import EvaluationSummary, MetricResult
from veris.notifications.templates.evaluation_completed import EvaluationCompletedTemplate


def _summary(**overrides: object) -> EvaluationSummary:
    now = datetime.now(UTC)
    data: dict[str, object] = {
        "run_id": "run-1",
        "task_name": "email_classification",
        "total_records": 10,
        "successful_predictions": 9,
        "failed_predictions": 1,
        "metrics": [MetricResult(metric_name="accuracy", value=0.9)],
        "started_at": now,
        "completed_at": now,
        "duration_seconds": 5.0,
    }
    data.update(overrides)
    return EvaluationSummary.model_validate(data)


def test_render_is_always_pass_severity() -> None:
    """This template is informational, never an alert — severity is always PASS."""
    message = EvaluationCompletedTemplate(_summary()).render()
    assert message.severity == "PASS"


def test_render_includes_success_rate_and_metrics() -> None:
    """The message reports success rate and every metric value."""
    message = EvaluationCompletedTemplate(_summary()).render()
    assert message.summary_fields["Success Rate"] == "90.0%"
    assert message.summary_fields["accuracy"] == "0.9"


def test_render_includes_report_link_when_provided() -> None:
    """A report_url becomes a 'Report' link; omitted entirely when absent."""
    with_link = EvaluationCompletedTemplate(_summary(), report_url="https://reports/run-1").render()
    without_link = EvaluationCompletedTemplate(_summary()).render()
    assert with_link.links == {"Report": "https://reports/run-1"}
    assert without_link.links == {}


def test_render_dedup_key_is_scoped_to_run_id() -> None:
    """The dedup key includes the run_id, so different runs never collide."""
    message = EvaluationCompletedTemplate(_summary(run_id="run-42")).render()
    assert message.metadata["dedup_key"] == "evaluation_completed:run-42"
