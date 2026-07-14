"""`NotificationStep`: alerts engineers about the candidate run via the notification platform.

Wraps `AlertEvaluator` and `NotificationDispatcher` — no policy or channel
logic is duplicated. Picks `RegressionTemplate` when a non-PASS comparison
exists, otherwise falls back to `EvaluationCompletedTemplate`, mirroring
the same "regression, or just informational" split `veris.notifications`
already models via severity.
"""

from __future__ import annotations

import logging

from veris.evaluation.results import EvaluationResult
from veris.notifications import create_default_alert_policies, create_default_dispatcher
from veris.notifications.dispatcher import NotificationDispatcher
from veris.notifications.evaluator import AlertEvaluator
from veris.notifications.models import NotificationMessage
from veris.notifications.policies.base import AlertContext
from veris.notifications.templates.evaluation_completed import EvaluationCompletedTemplate
from veris.notifications.templates.regression import RegressionTemplate
from veris.pipeline.exceptions import MissingStepOutputError
from veris.pipeline.models import PipelineContext
from veris.pipeline.step import PipelineStep
from veris.regression.reports import RegressionResult

_LOGGER = logging.getLogger(__name__)


class NotificationStep(PipelineStep):
    """Evaluates alert policies for the candidate run and dispatches the resulting message."""

    name = "notification"
    required = False

    def __init__(
        self,
        *,
        evaluator: AlertEvaluator | None = None,
        dispatcher: NotificationDispatcher | None = None,
    ) -> None:
        """Initialize the step.

        Args:
            evaluator: Evaluates alert policies. Defaults to an
                `AlertEvaluator` built from `create_default_alert_policies()`.
            dispatcher: Sends the resulting message to configured channels.
                Defaults to `create_default_dispatcher()`.
        """
        self._evaluator = evaluator or AlertEvaluator(create_default_alert_policies())
        self._dispatcher = dispatcher or create_default_dispatcher()

    async def run(self, context: PipelineContext) -> PipelineContext:
        """Evaluate alert policies and dispatch a notification for this run.

        Args:
            context: The pipeline state so far; must already have
                `run_metadata` and `evaluation_result` set by `EvaluationStep`.

        Returns:
            `context` with `notification_results` populated (empty if the
            message was suppressed by deduplication).

        Raises:
            MissingStepOutputError: If `EvaluationStep` has not run yet.
        """
        evaluation_result = context.evaluation_result
        run_metadata = context.run_metadata
        if evaluation_result is None or run_metadata is None:
            raise MissingStepOutputError(
                "NotificationStep requires EvaluationStep to have populated "
                "context.evaluation_result and context.run_metadata first"
            )

        alert_context = AlertContext(
            run_metadata=run_metadata, regression=context.regression_result
        )
        decisions = self._evaluator.evaluate(alert_context)
        overall_severity = self._evaluator.overall_severity(decisions)
        message = self._render_message(
            evaluation_result=evaluation_result,
            regression_result=context.regression_result,
            report_url=context.report_url,
            overall_severity=overall_severity,
        )

        results = await self._dispatcher.dispatch(message)
        context.notification_results = results
        _LOGGER.info(
            "Notification dispatched: severity=%s channels_contacted=%d",
            overall_severity,
            len(results),
        )
        return context

    @staticmethod
    def _render_message(
        *,
        evaluation_result: EvaluationResult,
        regression_result: RegressionResult | None,
        report_url: str | None,
        overall_severity: str,
    ) -> NotificationMessage:
        """Choose and render the appropriate template for this run.

        Args:
            evaluation_result: The completed run to summarize.
            regression_result: A baseline comparison for this run, if any.
            report_url: A link to the run's HTML report, if one was generated.
            overall_severity: The combined severity from every fired alert policy.

        Returns:
            A `RegressionTemplate` message when a non-PASS comparison
            exists, otherwise an `EvaluationCompletedTemplate` message.
        """
        if regression_result is not None and overall_severity != "PASS":
            return RegressionTemplate(regression_result, report_url=report_url).render()
        return EvaluationCompletedTemplate(
            evaluation_result.summary, report_url=report_url
        ).render()
