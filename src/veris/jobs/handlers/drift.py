"""Drift job handler: analyzes a task's run history for slow metric drift and notifies.

Mirrors `veris.pipeline.drift_check` exactly, reusing the same unchanged
`DriftEngine`, `create_default_dispatcher`, and `SlowDriftWarningTemplate`
building blocks — this handler is simply a second way to trigger the same
scheduled analysis, via a job queue instead of a standalone CLI process.
"""

from __future__ import annotations

import logging
from typing import Any

from veris.notifications import create_default_dispatcher
from veris.notifications.drift import DriftEngine
from veris.notifications.templates.drift_warning import SlowDriftWarningTemplate
from veris.storage import create_default_run_store

_LOGGER = logging.getLogger(__name__)

_DEFAULT_METRICS = ("accuracy", "latency", "cost")


async def run_drift_job(payload: dict[str, Any]) -> dict[str, Any]:
    """Analyze a task's persisted run history for degrading metrics and notify on drift.

    Args:
        payload: Must contain `task_name`. May contain `database_url` and
            `metrics` (defaults to accuracy/latency/cost).

    Returns:
        A dict with every metric analyzed and which ones are degrading.

    Raises:
        KeyError: If `task_name` is missing from the payload.
    """
    task_name = payload["task_name"]
    run_store = create_default_run_store(payload.get("database_url"))
    history = run_store.query_runs(task_name=task_name)
    engine = DriftEngine()
    dispatcher = create_default_dispatcher()
    metrics = payload.get("metrics") or list(_DEFAULT_METRICS)

    degrading: list[str] = []
    for metric_name in metrics:
        result = engine.analyze(history, metric_name=metric_name)
        if result is None:
            continue
        if result.is_degrading:
            degrading.append(metric_name)
            await dispatcher.dispatch(SlowDriftWarningTemplate(result).render())

    _LOGGER.info("Drift job completed: task_name=%s degrading=%s", task_name, degrading)
    return {"task_name": task_name, "analyzed_metrics": metrics, "degrading_metrics": degrading}
