"""Configurable regression severity levels.

Default levels (`PASS` < `WARNING` < `CRITICAL`) are pre-registered below,
but new levels can be added via `register_severity()` without modifying
`RegressionEngine` or any rule — severities are compared by their
registered rank, never by a fixed `Enum`.
"""

from __future__ import annotations

import logging

from veris.regression.exceptions import UnknownSeverityError

_LOGGER = logging.getLogger(__name__)

_SEVERITY_RANKS: dict[str, int] = {}


def register_severity(name: str, rank: int) -> None:
    """Register a severity level and its rank.

    Higher rank means more severe. Re-registering an existing name updates
    its rank.

    Args:
        name: The severity name, e.g. 'WARNING'.
        rank: The severity's rank; higher is more severe.

    Raises:
        ValueError: If `name` is blank.
    """
    if not name or not name.strip():
        raise ValueError("severity name must not be blank")
    if name in _SEVERITY_RANKS and _SEVERITY_RANKS[name] != rank:
        _LOGGER.warning(
            "Overwriting severity rank: %s (%d -> %d)", name, _SEVERITY_RANKS[name], rank
        )
    _LOGGER.info("Registering severity: %s (rank=%d)", name, rank)
    _SEVERITY_RANKS[name] = rank


def get_severity_rank(name: str) -> int:
    """Look up the rank registered for a severity name.

    Args:
        name: The severity name, e.g. 'CRITICAL'.

    Returns:
        The severity's registered rank.

    Raises:
        UnknownSeverityError: If `name` has not been registered.
    """
    try:
        return _SEVERITY_RANKS[name]
    except KeyError as exc:
        _LOGGER.error("Unknown severity requested: %s (known: %s)", name, sorted(_SEVERITY_RANKS))
        raise UnknownSeverityError(
            f"Unknown severity {name!r}. Known severities: {list_severities()}"
        ) from exc


def combine_severities(severities: list[str]) -> str:
    """Return the most severe (highest-ranked) severity in a list.

    Args:
        severities: Severity names to combine.

    Returns:
        The highest-ranked severity, or `'PASS'` if `severities` is empty.

    Raises:
        UnknownSeverityError: If any severity in the list is unregistered.
    """
    if not severities:
        return "PASS"
    return max(severities, key=get_severity_rank)


def list_severities() -> list[str]:
    """Return all registered severity names, ordered from least to most severe.

    Returns:
        Severity names sorted by ascending rank.
    """
    return sorted(_SEVERITY_RANKS, key=_SEVERITY_RANKS.__getitem__)


register_severity("PASS", 0)
register_severity("WARNING", 1)
register_severity("CRITICAL", 2)
