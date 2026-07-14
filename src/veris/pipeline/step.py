"""`PipelineStep`: the interface every independent pipeline stage implements.

Mirrors `NotificationChannel` and `RegressionRule` from earlier phases: one
abstract async method, a registered `name`, and constructor-injected
dependencies on whatever engine the step wraps. `required` is what makes
partial failure recovery possible — `Pipeline` halts on a required step's
failure but keeps going past an optional one's.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.pipeline.models import PipelineContext


class PipelineStep(ABC):
    """A single, independently testable stage in an evaluation `Pipeline`."""

    name: str
    required: bool = True

    @abstractmethod
    async def run(self, context: PipelineContext) -> PipelineContext:
        """Execute this step, reading and extending the shared pipeline context.

        Args:
            context: The pipeline state accumulated by every step so far.

        Returns:
            The same `context`, mutated with this step's output. Steps
            return it (rather than mutating implicitly) so the call site
            in `Pipeline.run()` reads as a clear, explicit data flow.

        Raises:
            MissingStepOutputError: If a required predecessor step's output
                is absent from `context`.
            Exception: Any failure from the wrapped engine propagates
                unchanged; `Pipeline` is responsible for catching it and
                deciding whether it halts the run.
        """
