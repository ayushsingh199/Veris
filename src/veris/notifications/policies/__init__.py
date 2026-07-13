"""Pluggable alert policies: context in, a structured `AlertDecision` out."""

from __future__ import annotations

from veris.notifications.policies.base import (
    AbsoluteMetricThresholdPolicy,
    AlertContext,
    AlertDecision,
    AlertPolicy,
)
from veris.notifications.policies.cost import CostAlertPolicy
from veris.notifications.policies.drift import DriftAlertPolicy
from veris.notifications.policies.latency import LatencyAlertPolicy
from veris.notifications.policies.regression import RegressionAlertPolicy
from veris.notifications.policies.severity import SeverityAlertPolicy

__all__ = [
    "AbsoluteMetricThresholdPolicy",
    "AlertContext",
    "AlertDecision",
    "AlertPolicy",
    "CostAlertPolicy",
    "DriftAlertPolicy",
    "LatencyAlertPolicy",
    "RegressionAlertPolicy",
    "SeverityAlertPolicy",
]
