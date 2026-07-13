"""Tests for `DriftResult`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from veris.notifications.drift.models import DriftResult


def _base_kwargs() -> dict[str, object]:
    return {
        "metric_name": "accuracy",
        "task_name": "email_classification",
        "window_size": 5,
        "recent_average": 0.8,
        "previous_average": 0.9,
        "percent_change": -0.111,
        "trend": "degrading",
        "is_degrading": True,
        "data_points": 10,
        "evaluated_at": datetime.now(UTC),
    }


def test_valid_construction() -> None:
    """A well-formed DriftResult constructs successfully."""
    result = DriftResult(**_base_kwargs())
    assert result.trend == "degrading"


def test_rejects_blank_metric_name_and_task_name() -> None:
    """metric_name and task_name must not be blank."""
    with pytest.raises(ValidationError):
        DriftResult(**{**_base_kwargs(), "metric_name": "  "})
    with pytest.raises(ValidationError):
        DriftResult(**{**_base_kwargs(), "task_name": ""})


def test_rejects_non_positive_window_size_and_data_points() -> None:
    """window_size and data_points must be at least 1."""
    with pytest.raises(ValidationError):
        DriftResult(**{**_base_kwargs(), "window_size": 0})
    with pytest.raises(ValidationError):
        DriftResult(**{**_base_kwargs(), "data_points": 0})


def test_rejects_naive_evaluated_at() -> None:
    """evaluated_at must be timezone-aware."""
    with pytest.raises(ValidationError):
        DriftResult(**{**_base_kwargs(), "evaluated_at": datetime(2026, 1, 1)})


def test_percent_change_may_be_none() -> None:
    """percent_change defaults to, and may explicitly be, None."""
    result = DriftResult(**{**_base_kwargs(), "percent_change": None})
    assert result.percent_change is None
