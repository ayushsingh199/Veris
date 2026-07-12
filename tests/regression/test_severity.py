"""Tests for the severity rank registry."""

from __future__ import annotations

import pytest

from veris.regression.exceptions import UnknownSeverityError
from veris.regression.severity import (
    combine_severities,
    get_severity_rank,
    list_severities,
    register_severity,
)


def test_default_severities_are_registered_in_order() -> None:
    """PASS < WARNING < CRITICAL are pre-registered with ascending rank."""
    assert list_severities() == ["PASS", "WARNING", "CRITICAL"]


def test_get_severity_rank_returns_registered_rank() -> None:
    """get_severity_rank returns the rank a severity was registered with."""
    assert get_severity_rank("CRITICAL") > get_severity_rank("WARNING") > get_severity_rank("PASS")


def test_get_severity_rank_raises_for_unknown_severity() -> None:
    """An unregistered severity name raises UnknownSeverityError."""
    with pytest.raises(UnknownSeverityError, match="NOT_REGISTERED"):
        get_severity_rank("NOT_REGISTERED")


def test_register_severity_rejects_blank_name() -> None:
    """A blank severity name is rejected."""
    with pytest.raises(ValueError, match="blank"):
        register_severity("", 5)


def test_new_severity_can_be_registered_without_modifying_callers() -> None:
    """A new severity level can be added and immediately participates in ranking."""
    register_severity("BLOCKER", 99)

    assert "BLOCKER" in list_severities()
    assert combine_severities(["WARNING", "BLOCKER"]) == "BLOCKER"


def test_register_severity_overwrite_logs_warning(caplog: pytest.LogCaptureFixture) -> None:
    """Re-registering an existing severity with a different rank logs a warning."""
    register_severity("EXPERIMENTAL", 50)
    with caplog.at_level("WARNING", logger="veris.regression.severity"):
        register_severity("EXPERIMENTAL", 51)

    assert get_severity_rank("EXPERIMENTAL") == 51
    assert any("Overwriting" in record.message for record in caplog.records)


def test_combine_severities_returns_most_severe() -> None:
    """combine_severities returns the highest-ranked severity in the list."""
    assert combine_severities(["PASS", "WARNING", "PASS"]) == "WARNING"
    assert combine_severities(["CRITICAL", "WARNING"]) == "CRITICAL"


def test_combine_severities_empty_list_is_pass() -> None:
    """combine_severities of an empty list defaults to PASS."""
    assert combine_severities([]) == "PASS"


def test_combine_severities_single_item() -> None:
    """combine_severities of a single-item list returns that item."""
    assert combine_severities(["CRITICAL"]) == "CRITICAL"
