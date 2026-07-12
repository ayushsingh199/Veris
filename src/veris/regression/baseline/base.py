"""Abstract baseline strategy interface — the plugin point for baseline selection.

`RegressionEngine` depends only on this interface, injected via DI (no
name registry, unlike metrics/rules — nothing needs to construct a
strategy dynamically from a config string). Adding a new strategy is a
new class implementing `resolve()`; existing code never changes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.regression.models import BaselineReference


class BaselineStrategy(ABC):
    """Resolves which run to use as the baseline for a candidate comparison."""

    name: str

    @abstractmethod
    def resolve(self, *, task_name: str, candidate_run_id: str) -> BaselineReference:
        """Resolve the baseline run for a candidate comparison.

        Args:
            task_name: The task both the baseline and candidate belong to.
            candidate_run_id: The run id being evaluated against a baseline.

        Returns:
            A `BaselineReference` identifying the chosen baseline run.

        Raises:
            BaselineNotFoundError: If no suitable baseline can be resolved.
        """
