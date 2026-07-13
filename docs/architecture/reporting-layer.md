# Reporting Layer

`veris.reporting` turns already-computed evaluation/regression data into a
standalone HTML (or JSON/Markdown) dashboard. It never recomputes a
metric or a regression rule, and it never touches a `RunStore` — it only
consumes the plain Pydantic models Phases 5-7 already produce.

## ViewModel pipeline

```mermaid
flowchart TB
    REQUEST["ReportRequest<br/>(EvaluationResult, RegressionResult?,<br/>RunMetadata?, ArtifactManifest?, history, comparison_history)"]
    REQUEST --> BUILDER["ReportBuilder.build()"]

    BUILDER --> SECTIONS
    subgraph SECTIONS["sections/ — 9 independent pure functions"]
        OVERVIEW["build_overview_section"]
        METRICS["build_metric_section"]
        REGRESSION["build_regression_section"]
        RULES["build_rule_results_section"]
        PREDICTIONS["build_prediction_section"]
        ARTIFACTS["build_artifact_section"]
        RUNMETA["build_run_metadata_section"]
        TIMELINE["build_timeline_section"]
        STORAGEMETA["build_storage_metadata_section"]
    end

    BUILDER --> CHARTSTEP["charts.build_chart_section()"]
    SECTIONS --> VM["ReportViewModel<br/>(typed, pre-formatted — templates render only this)"]
    CHARTSTEP --> VM

    VM --> RENDERER["HtmlRenderer / exporters"]
    RENDERER --> OUT["report.html · report.json · report.md"]

    classDef port fill:#fff4e5,stroke:#c98a1f
    class BUILDER port
```

**Why templates never see `EvaluationResult`:** every section builder
returns a section-specific view model (`OverviewSection`, `MetricSection`,
...) with fields already formatted for display (`"92.3%"`, not `0.923`;
a `Badge`, not a raw severity string). `formatting.py` is the one place
that knows a metric named `"latency"` is measured in milliseconds — no
template, and no other section builder, duplicates that knowledge.
Adding a tenth section is a new file in `sections/` plus one line in
`ReportBuilder.build()`; no existing section builder changes.

## Chart pipeline

```mermaid
flowchart LR
    HISTORY["ReportRequest.history<br/>(list[RunMetadata])"]
    COMPARISONS["ReportRequest.comparison_history<br/>(list[RegressionSummary])"]
    RESULT["ReportRequest.result<br/>(EvaluationResult)"]

    HISTORY --> TRENDS["trends.py<br/>(accuracy / latency / cost / token_usage)"]
    HISTORY --> RUNTIMELINE["run_timeline.py"]
    RESULT --> CATACC["category_accuracy.py"]
    COMPARISONS --> REGCHARTS["regression_charts.py<br/>(timeline + severity distribution)"]

    TRENDS --> FIGS["plotly.graph_objects.Figure | None<br/>(None = not enough data, silently skipped)"]
    RUNTIMELINE --> FIGS
    CATACC --> FIGS
    REGCHARTS --> FIGS

    FIGS --> RENDER["charts.base.render_chart()"]
    RENDER --> CHARTSECTION["ChartSection<br/>(dict[name, RenderedChart])"]
    CHARTSECTION --> VM2["ReportViewModel.charts"]

    classDef port fill:#fff4e5,stroke:#c98a1f
    class RENDER port
```

**Charts are fully rendered before a template ever runs:**
`render_chart()` converts a `Figure` into an embeddable `<div>`+`<script>`
HTML fragment (`to_html(full_html=False, include_plotlyjs=False)`) —
templates only place these fragments, they never call Plotly. The
Plotly.js library itself (several MB) is embedded exactly once, in
`<head>`, by `HtmlRenderer`, ahead of every chart's script — never
per-chart, and never from a CDN.

## Standalone HTML generation

`HtmlRenderer` reads `templates/report.html` (Jinja2, `FileSystemLoader`)
plus `static/report.css` and `static/report.js` from disk once per
render, and inlines all three directly into the document: `<style>` for
the CSS, one `<script>` for Plotly.js (only if any chart exists), and one
`<script>` for the report's own interactivity (dark-mode toggle,
sticky-nav highlighting). The resulting file has zero external
dependencies — no CDN, no `<link>`, no separate asset files — so it can
be opened from disk, emailed, or served from any static host unmodified.
