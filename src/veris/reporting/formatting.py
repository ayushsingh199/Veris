"""Shared display-formatting helpers used by every section builder.

Formatting lives here, not in Jinja templates or view models themselves,
so it's independently unit-testable and every section renders numbers the
same way. `formatting.py` is the *only* place in `veris.reporting` that
knows what unit a given metric name is measured in.
"""

from __future__ import annotations

from datetime import datetime

from veris.reporting.view_models.badges import Badge

_PERCENT_METRICS = {"accuracy", "category_accuracy", "summary_judge"}
_MILLISECOND_METRICS = {"latency"}
_CURRENCY_METRICS = {"cost"}
_COUNT_METRICS = {"token_usage"}


def format_percent(value: float) -> str:
    """Format a `[0.0, 1.0]` fraction as a percentage string.

    Args:
        value: The fraction to format.

    Returns:
        A string like `"92.3%"`.
    """
    return f"{value * 100:.1f}%"


def format_ms(value: float) -> str:
    """Format a millisecond value.

    Args:
        value: The duration in milliseconds.

    Returns:
        A string like `"842 ms"`.
    """
    return f"{value:.0f} ms"


def format_currency(value: float) -> str:
    """Format a USD cost value.

    Args:
        value: The cost in US dollars.

    Returns:
        A string like `"$0.0042"`.
    """
    return f"${value:.4f}"


def format_count(value: float) -> str:
    """Format a raw count value with thousands separators.

    Args:
        value: The count to format.

    Returns:
        A string like `"12,480"`.
    """
    return f"{value:,.0f}"


def format_duration(seconds: float) -> str:
    """Format a duration in seconds as a compact human-readable string.

    Args:
        seconds: The duration in seconds. Assumed non-negative.

    Returns:
        A string like `"1m 23s"` or `"4.20s"` for sub-minute durations.
    """
    if seconds < 60:
        return f"{seconds:.2f}s"
    minutes, remainder = divmod(int(seconds), 60)
    return f"{minutes}m {remainder}s"


def format_datetime(value: datetime) -> str:
    """Format a timezone-aware datetime for display.

    Args:
        value: The datetime to format.

    Returns:
        A string like `"2026-07-13 14:30:00 UTC"`.
    """
    return value.strftime("%Y-%m-%d %H:%M:%S %Z")


def format_metric_value(metric_name: str, value: float) -> str:
    """Format a metric's value according to its known unit, or a plain number.

    Args:
        metric_name: The metric's registered name, e.g. `'accuracy'`.
        value: The metric's numeric value.

    Returns:
        A display-ready string, dispatched by `metric_name`.
    """
    if metric_name in _PERCENT_METRICS:
        return format_percent(value)
    if metric_name in _MILLISECOND_METRICS:
        return format_ms(value)
    if metric_name in _CURRENCY_METRICS:
        return format_currency(value)
    if metric_name in _COUNT_METRICS:
        return format_count(value)
    return f"{value:.4g}"


def severity_badge(severity: str) -> Badge:
    """Build a `Badge` for a regression severity name.

    Args:
        severity: A registered severity name, e.g. `'PASS'`, `'WARNING'`, `'CRITICAL'`.

    Returns:
        A `Badge` with a variant matching known severities, or `'info'` for
        any custom severity registered beyond the three defaults.
    """
    variant = {"PASS": "pass", "WARNING": "warning", "CRITICAL": "critical"}.get(severity, "info")
    return Badge(label=severity, variant=variant)


def pass_fail_badge(passed: bool) -> Badge:
    """Build a `Badge` for a boolean pass/fail outcome.

    Args:
        passed: Whether the outcome is a pass.

    Returns:
        A `Badge` labeled "Pass" or "Fail".
    """
    return (
        Badge(label="Pass", variant="pass") if passed else Badge(label="Fail", variant="critical")
    )


def prediction_status_badge(error: str | None) -> Badge:
    """Build a `Badge` for a single prediction's success/failure state.

    Args:
        error: The prediction's error message, or None if it succeeded.

    Returns:
        A `Badge` labeled "Success" or "Failed".
    """
    return (
        Badge(label="Success", variant="pass")
        if error is None
        else Badge(label="Failed", variant="critical")
    )


def diff_status_badge(status: str) -> Badge:
    """Build a `Badge` and CSS diff class for a `PredictionDelta.status` value.

    Args:
        status: One of `'new_failure'`, `'resolved_failure'`, `'unchanged_failure'`,
            `'changed_output'`.

    Returns:
        A `Badge` describing the change, human-readable.
    """
    labels: dict[str, tuple[str, str]] = {
        "new_failure": ("New failure", "critical"),
        "resolved_failure": ("Resolved", "pass"),
        "unchanged_failure": ("Still failing", "warning"),
        "changed_output": ("Output changed", "info"),
    }
    label, variant = labels.get(status, (status, "neutral"))
    return Badge(label=label, variant=variant)
