# Overall Architecture

Veris is built in layers, one per phase, each depending only on the layers
below it. `regression` depends on `evaluation`'s artifacts; `evaluation`
depends on `prompts`, `golden_dataset`, and `llm`; `storage` depends on
both `evaluation` and `regression` (it persists runs *and* comparisons),
but neither of those packages depends on `storage` back; `reporting`
depends on the plain models `evaluation`, `regression`, and `storage`
already produce; `notifications` depends on `regression` (comparisons)
and `RunMetadata` (run history, however it was loaded), the same
"consume plain models, never the source" contract every layer above
`evaluation` follows. `pipeline` sits on top of all of them — it
orchestrates `evaluation`, `regression`, `storage`, `reporting`, and
`notifications` into one ordered run, and separately reports the outcome
to an SCM platform, without any of those six packages knowing `pipeline`
exists. `api` sits on top of everything — it exposes `evaluation`,
`regression`, `storage`, `reporting`, `notifications`, and `pipeline`
through a REST interface, again without any of those six packages
knowing `api` exists. Nothing in Phases 1-10 changed to gain a REST API.
No layer knows email classification is the only task in use today — that
knowledge lives entirely in `EmailClassificationTaskHandler` and the
golden dataset content.

```mermaid
flowchart TB
    subgraph Data["Versioned data (git-tracked)"]
        PROMPTS["prompts/*.yaml"]
        DATASET["golden_dataset/*.json"]
    end

    subgraph P2["Phase 2 — veris.prompts"]
        PROMPTLOADER["PromptLoader"]
    end

    subgraph P4A["Phase 4 — veris.golden_dataset"]
        DATASETLOADER["GoldenDatasetLoader"]
    end

    subgraph P4B["Phase 4 — veris.llm"]
        FACTORY["LLMFactory + provider registry"]
        PROVIDERS["OpenAI / Mock / Anthropic providers"]
    end

    subgraph P5["Phase 5 — veris.evaluation"]
        RUNNER["EvaluationRunner"]
        TASKHANDLER["TaskHandler (email_classification)"]
        METRICS["Metric plugins"]
        ARTIFACTS["artifacts/&lt;run_id&gt;/*.json"]
    end

    subgraph P6["Phase 6 — veris.regression"]
        HISTORY["RunHistoryRepository"]
        BASELINE["BaselineStrategy"]
        DIFF["DiffEngine"]
        RULES["RegressionRule plugins"]
        ENGINE["RegressionEngine"]
    end

    subgraph P7["Phase 7 — veris.storage"]
        RUNSTORE["RunStore (interface)"]
        SQLITESTORE["SQLiteRunStore + legacy adapters"]
        DB[("runs / tasks / metrics / predictions /<br/>artifacts / run_tags / comparisons / rule_results")]
    end

    subgraph P8["Phase 8 — veris.reporting"]
        REQUEST["ReportRequest"]
        BUILDER["ReportBuilder + sections/"]
        CHARTS["charts/ (Plotly)"]
        RENDERER["HtmlRenderer + exporters/"]
    end

    subgraph P9["Phase 9 — veris.notifications"]
        DRIFTENGINE["DriftEngine"]
        ALERTPOLICIES["policies/ + AlertEvaluator"]
        TEMPLATES["templates/"]
        NOTIFYDISPATCH["NotificationDispatcher<br/>(+ Deduplicator)"]
    end

    subgraph P10["Phase 10 — veris.pipeline"]
        PIPELINE["Pipeline + 7 steps"]
        EVALPIPELINE["EvaluationPipeline<br/>(+ MergePolicy)"]
        SCM["SCMProvider<br/>(GitHubProvider today)"]
        CLI["__main__ CLI"]
    end

    subgraph P11["Phase 11 — veris.api"]
        ROUTERS["routers/v1/"]
        SERVICES["services/<br/>(compose everything below)"]
        FASTAPIAPP["create_app()"]
    end

    PROMPTS --> PROMPTLOADER
    DATASET --> DATASETLOADER
    PROMPTLOADER --> RUNNER
    DATASETLOADER --> TASKHANDLER
    TASKHANDLER --> RUNNER
    FACTORY --> PROVIDERS
    PROVIDERS --> RUNNER
    RUNNER --> METRICS
    RUNNER --> ARTIFACTS
    ARTIFACTS --> HISTORY
    ARTIFACTS --> DIFF
    HISTORY --> BASELINE
    BASELINE --> ENGINE
    DIFF --> ENGINE
    RULES --> ENGINE
    RUNNER -.->|"EvaluationResult"| RUNSTORE
    ENGINE -.->|"RegressionResult"| RUNSTORE
    RUNSTORE --> SQLITESTORE
    SQLITESTORE --> DB
    RUNNER -.->|"EvaluationResult"| REQUEST
    ENGINE -.->|"RegressionResult"| REQUEST
    SQLITESTORE -.->|"RunMetadata, history"| REQUEST
    REQUEST --> BUILDER
    BUILDER --> CHARTS
    BUILDER --> RENDERER
    SQLITESTORE -.->|"RunMetadata history"| DRIFTENGINE
    ENGINE -.->|"RegressionResult"| ALERTPOLICIES
    DRIFTENGINE --> ALERTPOLICIES
    ALERTPOLICIES --> TEMPLATES
    TEMPLATES --> NOTIFYDISPATCH
    RUNNER -.->|"orchestrated by"| PIPELINE
    ENGINE -.->|"orchestrated by"| PIPELINE
    BUILDER -.->|"orchestrated by"| PIPELINE
    NOTIFYDISPATCH -.->|"orchestrated by"| PIPELINE
    SQLITESTORE -.->|"orchestrated by"| PIPELINE
    PIPELINE --> EVALPIPELINE
    EVALPIPELINE --> CLI
    CLI --> SCM
    RUNNER -.->|"orchestrated by"| SERVICES
    ENGINE -.->|"orchestrated by"| SERVICES
    BUILDER -.->|"orchestrated by"| SERVICES
    NOTIFYDISPATCH -.->|"orchestrated by"| SERVICES
    SQLITESTORE -.->|"orchestrated by"| SERVICES
    EVALPIPELINE -.->|"orchestrated by"| SERVICES
    SERVICES --> ROUTERS
    ROUTERS --> FASTAPIAPP

    classDef data fill:#e8f0fe,stroke:#4a6fa5
    classDef phase fill:#fff,stroke:#888
    class PROMPTS,DATASET,ARTIFACTS,DB data
```

**Why this shape matters:** every arrow points one direction. `regression`
can be deleted entirely and `evaluation` still works standalone; `llm` can
gain a new provider without `evaluation` or `regression` changing; a new
task (SQL generation, RAG) is a new `TaskHandler`, not a change to
`EvaluationRunner`. `storage`, `reporting`, and `notifications` are
additive the same way: the dashed arrows show that `EvaluationRunner`,
`RegressionEngine`, and `SQLiteRunStore` produce or hold the models these
later layers consume, but none of them construct or require a
`ReportBuilder` or a `NotificationDispatcher` — every earlier phase's
zero-config default is unchanged. `pipeline` is additive the same way
once more, one level up: it's the only package that imports `evaluation`,
`regression`, `storage`, `reporting`, *and* `notifications` together, but
none of those five packages imports anything from `pipeline` — deleting
`veris.pipeline` entirely would leave every earlier phase fully
functional, exactly like deleting `notifications` in Phase 9 or `storage`
in Phase 7. `api` is additive one level up again: `veris.api.services`
is the only code that imports all six lower packages (including
`pipeline`) at once, but none of them import anything from `veris.api` —
deleting the entire API layer would leave the CLI-driven platform from
Phases 1-10 fully functional, unchanged.
