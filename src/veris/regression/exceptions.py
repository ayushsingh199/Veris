"""Typed exceptions for the regression analysis engine."""

from __future__ import annotations


class RegressionError(Exception):
    """Base class for all regression analysis errors."""


class RunNotFoundError(RegressionError):
    """Raised when a requested run has no artifacts, or run history is empty."""


class BaselineNotFoundError(RegressionError):
    """Raised when a `BaselineStrategy` cannot resolve a suitable baseline run."""


class RuleNotRegisteredError(RegressionError):
    """Raised when a regression rule name has no registered `RegressionRule`."""


class UnknownSeverityError(RegressionError):
    """Raised when a severity name has not been registered."""
