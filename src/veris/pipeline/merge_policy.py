"""`MergePolicy`: decides whether a regression comparison should block a merge.

Part F's four examples — block on critical regressions, allow warnings,
allow experimental branches, custom thresholds — are all expressible as
constructor parameters of one class, not four different kinds of judgment.
Unlike `AlertPolicy` (five independent, pluggable policies with genuinely
different signals), merge blocking is a single threshold-plus-exemption
decision, so one configurable class is used instead of a plugin family.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.regression.severity import get_severity_rank, list_severities

_LOGGER = logging.getLogger(__name__)


class MergeDecision(BaseModel):
    """The structured outcome of evaluating a `MergePolicy` against one comparison."""

    model_config = ConfigDict(frozen=True)

    should_block: bool = Field(..., description="Whether the merge should be blocked.")
    reason: str = Field(..., description="A human-readable explanation of the decision.")

    @field_validator("reason")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank reason.

        Args:
            value: The raw `reason` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("reason must not be blank")
        return value


class MergePolicy:
    """Blocks a merge when a comparison's overall severity meets a configurable threshold."""

    def __init__(
        self,
        *,
        block_severity: str = "CRITICAL",
        exempt_branches: Sequence[str] = (),
    ) -> None:
        """Initialize the policy.

        Args:
            block_severity: The minimum `RegressionSummary.overall_severity`
                that triggers a block, e.g. `'CRITICAL'` blocks only critical
                regressions and allows warnings through; `'WARNING'` blocks
                on warnings too.
            exempt_branches: Branch names that are never blocked, regardless
                of severity (e.g. experimental or draft branches).

        Raises:
            ValueError: If `block_severity` is not a registered severity.
        """
        known = list_severities()
        if block_severity not in known:
            raise ValueError(f"block_severity must be one of {known}, got {block_severity!r}")
        self._block_severity = block_severity
        self._block_rank = get_severity_rank(block_severity)
        self._exempt_branches = frozenset(exempt_branches)

    def evaluate(self, *, branch: str, overall_severity: str) -> MergeDecision:
        """Decide whether a merge on `branch` should be blocked.

        Args:
            branch: The branch the pipeline ran against.
            overall_severity: The comparison's `RegressionSummary.overall_severity`.

        Returns:
            The `MergeDecision`.

        Raises:
            UnknownSeverityError: If `overall_severity` is not registered.
        """
        if branch in self._exempt_branches:
            _LOGGER.info("Merge policy: branch '%s' is exempt; not blocking", branch)
            return MergeDecision(
                should_block=False, reason=f"branch {branch!r} is exempt from merge blocking"
            )

        if get_severity_rank(overall_severity) >= self._block_rank:
            _LOGGER.warning(
                "Merge policy: blocking branch '%s' (severity=%s >= threshold=%s)",
                branch,
                overall_severity,
                self._block_severity,
            )
            return MergeDecision(
                should_block=True,
                reason=(
                    f"overall severity {overall_severity!r} meets the block threshold "
                    f"{self._block_severity!r}"
                ),
            )

        return MergeDecision(
            should_block=False,
            reason=(
                f"overall severity {overall_severity!r} is below the block threshold "
                f"{self._block_severity!r}"
            ),
        )
