"""Regression rule registry: maps rule names to `RegressionRule` implementations.

Rules self-register by calling `register_rule()` at the bottom of their own
module (see `veris.regression.rules.accuracy_drop`). This module and
`RegressionEngine` never need to change to add a new rule.
"""

from __future__ import annotations

import logging

from veris.regression.exceptions import RuleNotRegisteredError
from veris.regression.rules.base import RegressionRule

_LOGGER = logging.getLogger(__name__)

_REGISTRY: dict[str, type[RegressionRule]] = {}


def register_rule(name: str, rule_cls: type[RegressionRule]) -> None:
    """Register a `RegressionRule` implementation under a rule name.

    Args:
        name: The rule name, e.g. 'accuracy_drop'.
        rule_cls: The `RegressionRule` subclass implementing that rule.

    Raises:
        ValueError: If `name` is blank, or `rule_cls` does not subclass `RegressionRule`.
    """
    if not name or not name.strip():
        raise ValueError("rule name must not be blank")
    if not (isinstance(rule_cls, type) and issubclass(rule_cls, RegressionRule)):
        raise ValueError(f"{rule_cls!r} must be a subclass of RegressionRule")
    if name in _REGISTRY and _REGISTRY[name] is not rule_cls:
        _LOGGER.warning("Overwriting rule registration: %s", name)
    _LOGGER.info("Registering regression rule: %s -> %s", name, rule_cls.__name__)
    _REGISTRY[name] = rule_cls


def get_rule_class(name: str) -> type[RegressionRule]:
    """Look up the `RegressionRule` implementation registered under `name`.

    Args:
        name: The rule name, e.g. 'accuracy_drop'.

    Returns:
        The registered `RegressionRule` subclass.

    Raises:
        RuleNotRegisteredError: If no rule is registered under `name`.
    """
    try:
        return _REGISTRY[name]
    except KeyError as exc:
        _LOGGER.error("Unknown regression rule requested: %s (known: %s)", name, sorted(_REGISTRY))
        raise RuleNotRegisteredError(
            f"No regression rule registered as {name!r}. Known rules: {sorted(_REGISTRY)}"
        ) from exc


def list_rules() -> list[str]:
    """Return the names of all currently registered regression rules.

    Returns:
        A sorted list of registered rule names.
    """
    return sorted(_REGISTRY)
