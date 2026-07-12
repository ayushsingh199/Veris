"""Task handler registry: maps task names to `TaskHandler` instances.

Task handlers self-register by calling `register_task_handler()` at the
bottom of their own module (see `veris.evaluation.tasks.email_classification`).
This module and `EvaluationRunner` never need to change to add a new task.
"""

from __future__ import annotations

import logging

from veris.evaluation.exceptions import TaskNotRegisteredError
from veris.evaluation.task_handler import TaskHandler

_LOGGER = logging.getLogger(__name__)

_REGISTRY: dict[str, TaskHandler] = {}


def register_task_handler(name: str, handler: TaskHandler) -> None:
    """Register a `TaskHandler` instance under a task name.

    Args:
        name: The task name, e.g. 'email_classification'.
        handler: The `TaskHandler` instance implementing that task.

    Raises:
        ValueError: If `name` is blank, or `handler` is not a `TaskHandler`.
    """
    if not name or not name.strip():
        raise ValueError("task name must not be blank")
    if not isinstance(handler, TaskHandler):
        raise ValueError(f"{handler!r} must be an instance of TaskHandler")
    if name in _REGISTRY and _REGISTRY[name] is not handler:
        _LOGGER.warning("Overwriting task handler registration: %s", name)
    _LOGGER.info("Registering task handler: %s -> %s", name, type(handler).__name__)
    _REGISTRY[name] = handler


def get_task_handler(name: str) -> TaskHandler:
    """Look up the `TaskHandler` registered under `name`.

    Args:
        name: The task name, e.g. 'email_classification'.

    Returns:
        The registered `TaskHandler` instance.

    Raises:
        TaskNotRegisteredError: If no handler is registered under `name`.
    """
    try:
        return _REGISTRY[name]
    except KeyError as exc:
        _LOGGER.error("Unknown evaluation task requested: %s (known: %s)", name, sorted(_REGISTRY))
        raise TaskNotRegisteredError(
            f"No task handler registered as {name!r}. Known tasks: {sorted(_REGISTRY)}"
        ) from exc


def list_task_handlers() -> list[str]:
    """Return the names of all currently registered task handlers.

    Returns:
        A sorted list of registered task names.
    """
    return sorted(_REGISTRY)
