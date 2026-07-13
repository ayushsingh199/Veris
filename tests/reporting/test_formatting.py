"""Tests for shared display-formatting helpers."""

from __future__ import annotations

from datetime import UTC, datetime

from veris.reporting.formatting import (
    diff_status_badge,
    format_count,
    format_currency,
    format_datetime,
    format_duration,
    format_metric_value,
    format_ms,
    format_percent,
    pass_fail_badge,
    prediction_status_badge,
    severity_badge,
)


def test_format_percent() -> None:
    """format_percent renders a fraction as a one-decimal percentage."""
    assert format_percent(0.9234) == "92.3%"
    assert format_percent(0.0) == "0.0%"
    assert format_percent(1.0) == "100.0%"


def test_format_ms() -> None:
    """format_ms renders a millisecond value rounded to a whole number."""
    assert format_ms(842.4) == "842 ms"


def test_format_currency() -> None:
    """format_currency renders four decimal places with a dollar sign."""
    assert format_currency(0.0042) == "$0.0042"


def test_format_count() -> None:
    """format_count renders with thousands separators."""
    assert format_count(12480) == "12,480"


def test_format_duration_sub_minute() -> None:
    """format_duration renders sub-60s durations as seconds with two decimals."""
    assert format_duration(4.2) == "4.20s"


def test_format_duration_over_a_minute() -> None:
    """format_duration renders durations >= 60s as minutes and seconds."""
    assert format_duration(83) == "1m 23s"


def test_format_datetime() -> None:
    """format_datetime renders a timezone-aware datetime with its zone name."""
    value = datetime(2026, 7, 13, 14, 30, 0, tzinfo=UTC)
    assert format_datetime(value) == "2026-07-13 14:30:00 UTC"


def test_format_metric_value_dispatches_by_known_metric_name() -> None:
    """format_metric_value uses the right unit for each known metric name."""
    assert format_metric_value("accuracy", 0.9) == "90.0%"
    assert format_metric_value("category_accuracy", 0.5) == "50.0%"
    assert format_metric_value("summary_judge", 0.75) == "75.0%"
    assert format_metric_value("latency", 120.0) == "120 ms"
    assert format_metric_value("cost", 0.01) == "$0.0100"
    assert format_metric_value("token_usage", 5000.0) == "5,000"


def test_format_metric_value_falls_back_for_unknown_metric() -> None:
    """format_metric_value renders unknown metrics as a plain number."""
    assert format_metric_value("custom_metric", 3.14159) == "3.142"


def test_severity_badge_known_values() -> None:
    """severity_badge maps the three default severities to distinct variants."""
    assert severity_badge("PASS").variant == "pass"
    assert severity_badge("WARNING").variant == "warning"
    assert severity_badge("CRITICAL").variant == "critical"


def test_severity_badge_unknown_value_falls_back_to_info() -> None:
    """severity_badge maps any custom/unregistered severity to 'info'."""
    badge = severity_badge("BLOCKER")
    assert badge.label == "BLOCKER"
    assert badge.variant == "info"


def test_pass_fail_badge() -> None:
    """pass_fail_badge renders a green Pass or a red Fail."""
    assert pass_fail_badge(True) == pass_fail_badge(True)
    assert pass_fail_badge(True).variant == "pass"
    assert pass_fail_badge(False).variant == "critical"


def test_prediction_status_badge() -> None:
    """prediction_status_badge distinguishes success from failure by error presence."""
    assert prediction_status_badge(None).label == "Success"
    assert prediction_status_badge("boom").label == "Failed"


def test_diff_status_badge_known_statuses() -> None:
    """diff_status_badge maps every PredictionDeltaStatus to a distinct label/variant."""
    assert diff_status_badge("new_failure").variant == "critical"
    assert diff_status_badge("resolved_failure").variant == "pass"
    assert diff_status_badge("unchanged_failure").variant == "warning"
    assert diff_status_badge("changed_output").variant == "info"


def test_diff_status_badge_unknown_status_falls_back_to_neutral() -> None:
    """diff_status_badge renders any unrecognized status as a neutral badge."""
    badge = diff_status_badge("something_else")
    assert badge.label == "something_else"
    assert badge.variant == "neutral"
