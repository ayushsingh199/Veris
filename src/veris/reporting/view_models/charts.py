"""Chart view models: pre-rendered Plotly output, ready to embed."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class RenderedChart(BaseModel):
    """One chart, already rendered to an embeddable HTML fragment.

    `html` is a `<div>` + `<script>` fragment produced by
    `plotly.graph_objects.Figure.to_html(full_html=False, include_plotlyjs=False)`
    — it assumes the Plotly.js library is already loaded on the page once,
    globally, by the base report template.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    title: str
    html: str
    version: str


class ChartSection(BaseModel):
    """Every chart rendered for this report, keyed by canonical chart name."""

    model_config = ConfigDict(frozen=True)

    charts: dict[str, RenderedChart] = Field(default_factory=dict)
