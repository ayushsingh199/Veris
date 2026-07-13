"""Reusable, presentation-independent notification templates."""

from __future__ import annotations

from veris.notifications.templates.base import NotificationTemplate
from veris.notifications.templates.daily_summary import DailySummaryTemplate
from veris.notifications.templates.drift_warning import SlowDriftWarningTemplate
from veris.notifications.templates.evaluation_completed import EvaluationCompletedTemplate
from veris.notifications.templates.regression import RegressionTemplate
from veris.notifications.templates.system_error import SystemErrorTemplate

__all__ = [
    "DailySummaryTemplate",
    "EvaluationCompletedTemplate",
    "NotificationTemplate",
    "RegressionTemplate",
    "SlowDriftWarningTemplate",
    "SystemErrorTemplate",
]
