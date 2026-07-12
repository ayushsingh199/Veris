"""Tests for the regression rule registry."""

from __future__ import annotations

import pytest

from veris.regression.exceptions import RuleNotRegisteredError
from veris.regression.reports import RuleResult
from veris.regression.results import RunComparison
from veris.regression.rules.base import RegressionRule
from veris.regression.rules.registry import get_rule_class, list_rules, register_rule


class _FakeRule(RegressionRule):
    name = "fake-rule"

    def evaluate(self, comparison: RunComparison) -> RuleResult:
        return RuleResult(rule_name=self.name, severity="PASS", passed=True, message="ok")


def test_register_and_get_rule_class_round_trips() -> None:
    """A registered rule can be retrieved by name."""
    register_rule("fake-registry-test-rule", _FakeRule)

    assert get_rule_class("fake-registry-test-rule") is _FakeRule


def test_builtin_rules_are_registered_on_import() -> None:
    """Importing veris.regression.rules registers all five built-in rules."""
    import veris.regression.rules  # noqa: F401

    names = list_rules()
    for expected in [
        "accuracy_drop",
        "latency_increase",
        "cost_increase",
        "summary_score_drop",
        "token_spike",
    ]:
        assert expected in names


def test_get_rule_class_raises_for_unknown_name() -> None:
    """An unregistered rule name raises a descriptive error."""
    with pytest.raises(RuleNotRegisteredError, match="definitely-not-a-real-rule"):
        get_rule_class("definitely-not-a-real-rule")


def test_register_rule_rejects_blank_name() -> None:
    """A blank rule name is rejected."""
    with pytest.raises(ValueError, match="blank"):
        register_rule("", _FakeRule)


def test_register_rule_rejects_non_regression_rule_subclass() -> None:
    """A class that does not subclass RegressionRule is rejected."""

    class _NotARule:
        pass

    with pytest.raises(ValueError, match="RegressionRule"):
        register_rule("not-a-rule", _NotARule)  # type: ignore[arg-type]


def test_register_rule_overwrite_logs_warning(caplog: pytest.LogCaptureFixture) -> None:
    """Re-registering a name under a different class logs a warning but succeeds."""

    class _OtherFakeRule(RegressionRule):
        name = "other-fake-rule"

        def evaluate(self, comparison: RunComparison) -> RuleResult:
            return RuleResult(rule_name=self.name, severity="PASS", passed=True, message="ok")

    register_rule("overwrite-fake-rule", _FakeRule)
    with caplog.at_level("WARNING", logger="veris.regression.rules.registry"):
        register_rule("overwrite-fake-rule", _OtherFakeRule)

    assert get_rule_class("overwrite-fake-rule") is _OtherFakeRule
    assert any("Overwriting" in record.message for record in caplog.records)
