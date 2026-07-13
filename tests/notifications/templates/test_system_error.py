"""Tests for `SystemErrorTemplate`."""

from __future__ import annotations

from veris.notifications.templates.system_error import SystemErrorTemplate


def test_render_is_always_critical_severity() -> None:
    """A system error is always CRITICAL."""
    message = SystemErrorTemplate(RuntimeError("boom")).render()
    assert message.severity == "CRITICAL"


def test_render_from_exception_uses_class_name() -> None:
    """The title includes the exception's class name."""
    message = SystemErrorTemplate(ValueError("bad input")).render()
    assert message.title == "System Error: ValueError"
    assert message.body == "bad input"


def test_render_from_plain_string_uses_generic_error_type() -> None:
    """A plain string error (not an Exception) uses a generic 'Error' type label."""
    message = SystemErrorTemplate("something went wrong").render()
    assert message.title == "System Error: Error"
    assert message.body == "something went wrong"


def test_render_includes_context_as_summary_fields() -> None:
    """The context dict is surfaced as summary_fields."""
    message = SystemErrorTemplate(RuntimeError("boom"), context={"component": "RunStore"}).render()
    assert message.summary_fields == {"component": "RunStore"}


def test_render_dedup_key_includes_error_type_and_truncated_message() -> None:
    """The dedup key distinguishes different error types and messages."""
    message = SystemErrorTemplate(RuntimeError("connection lost")).render()
    assert message.metadata["dedup_key"] == "system_error:RuntimeError:connection lost"
