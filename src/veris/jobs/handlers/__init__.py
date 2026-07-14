"""Built-in job handlers: evaluation, reporting, notification, and drift jobs."""

from __future__ import annotations

import logging

from veris.jobs.handlers.drift import run_drift_job
from veris.jobs.handlers.evaluation import run_evaluation_job
from veris.jobs.handlers.notification import run_notification_job
from veris.jobs.handlers.reporting import run_reporting_job
from veris.jobs.runner import JobRunner

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "register_default_handlers",
    "run_drift_job",
    "run_evaluation_job",
    "run_notification_job",
    "run_reporting_job",
]

JOB_TYPE_EVALUATION = "evaluation"
JOB_TYPE_REPORTING = "reporting"
JOB_TYPE_NOTIFICATION = "notification"
JOB_TYPE_DRIFT = "drift"


def register_default_handlers(runner: JobRunner) -> None:
    """Register every built-in job handler on a `JobRunner`.

    Args:
        runner: The runner to register handlers on.
    """
    runner.register(JOB_TYPE_EVALUATION, run_evaluation_job)
    runner.register(JOB_TYPE_REPORTING, run_reporting_job)
    runner.register(JOB_TYPE_NOTIFICATION, run_notification_job)
    runner.register(JOB_TYPE_DRIFT, run_drift_job)
    _LOGGER.debug("Registered default job handlers: %s", runner.registered_job_types())
