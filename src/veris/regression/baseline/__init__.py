"""Baseline selection strategies.

`RegressionEngine` depends only on `BaselineStrategy`, injected via
constructor — a new strategy is a new class, never an edit to the engine.
"""

from __future__ import annotations

from veris.regression.baseline.base import BaselineStrategy
from veris.regression.baseline.best_accuracy import BestAccuracyStrategy
from veris.regression.baseline.latest_successful import LatestSuccessfulRunStrategy
from veris.regression.baseline.named import NamedBaselineStrategy
from veris.regression.baseline.previous_run import PreviousRunStrategy
from veris.regression.baseline.specific_run import SpecificRunStrategy

__all__ = [
    "BaselineStrategy",
    "BestAccuracyStrategy",
    "LatestSuccessfulRunStrategy",
    "NamedBaselineStrategy",
    "PreviousRunStrategy",
    "SpecificRunStrategy",
]
