"""`Badge`: a small colored status indicator, the one view model every section reuses."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

BadgeVariant = Literal["pass", "warning", "critical", "info", "neutral"]


class Badge(BaseModel):
    """A short label with a semantic color variant, rendered as a pill in the report."""

    model_config = ConfigDict(frozen=True)

    label: str = Field(..., description="The badge's display text, e.g. 'CRITICAL' or 'Success'.")
    variant: BadgeVariant = Field(
        ..., description="Which CSS color variant to render the badge in."
    )
