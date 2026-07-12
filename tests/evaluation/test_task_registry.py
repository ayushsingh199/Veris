"""Tests for the task handler registry."""

from __future__ import annotations

import pytest

from tests.evaluation.conftest import FakeTaskHandler
from veris.evaluation.exceptions import TaskNotRegisteredError
from veris.evaluation.task_registry import (
    get_task_handler,
    list_task_handlers,
    register_task_handler,
)


def test_register_and_get_task_handler_round_trips() -> None:
    """A registered handler can be retrieved by name."""
    handler = FakeTaskHandler()
    register_task_handler("fake-registry-test-task", handler)

    assert get_task_handler("fake-registry-test-task") is handler


def test_email_classification_is_registered_on_import() -> None:
    """Importing veris.evaluation.tasks registers 'email_classification'."""
    import veris.evaluation.tasks  # noqa: F401

    assert "email_classification" in list_task_handlers()


def test_get_task_handler_raises_for_unknown_name() -> None:
    """An unregistered task name raises a descriptive error."""
    with pytest.raises(TaskNotRegisteredError, match="definitely-not-a-real-task"):
        get_task_handler("definitely-not-a-real-task")


def test_register_task_handler_rejects_blank_name() -> None:
    """A blank task name is rejected."""
    with pytest.raises(ValueError, match="blank"):
        register_task_handler("", FakeTaskHandler())


def test_register_task_handler_rejects_non_task_handler_instance() -> None:
    """A non-TaskHandler object is rejected."""
    with pytest.raises(ValueError, match="TaskHandler"):
        register_task_handler("not-a-handler", object())  # type: ignore[arg-type]


def test_list_task_handlers_returns_sorted_names() -> None:
    """list_task_handlers returns names in sorted order."""
    register_task_handler("zzz-fake-task", FakeTaskHandler())
    register_task_handler("aaa-fake-task", FakeTaskHandler())

    names = list_task_handlers()

    assert names == sorted(names)
    assert "aaa-fake-task" in names
    assert "zzz-fake-task" in names


def test_register_task_handler_overwrite_logs_warning(caplog: pytest.LogCaptureFixture) -> None:
    """Re-registering a name under a different handler logs a warning but succeeds."""
    first = FakeTaskHandler()
    second = FakeTaskHandler()
    register_task_handler("overwrite-fake-task", first)

    with caplog.at_level("WARNING", logger="veris.evaluation.task_registry"):
        register_task_handler("overwrite-fake-task", second)

    assert get_task_handler("overwrite-fake-task") is second
    assert any("Overwriting" in record.message for record in caplog.records)
