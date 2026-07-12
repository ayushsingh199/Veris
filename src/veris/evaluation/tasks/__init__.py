"""Task handler implementations, self-registered into `task_registry` on import.

Adding a new evaluation task means adding a module here and importing it
below — `task_registry.py` and `EvaluationRunner` never change.
"""

from __future__ import annotations

from veris.evaluation.tasks import email_classification

__all__ = ["email_classification"]
