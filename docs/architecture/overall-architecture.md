# Overall Architecture

Veris is built in layers, one per phase, each depending only on the layers
below it. `regression` depends on `evaluation`'s artifacts; `evaluation`
depends on `prompts`, `golden_dataset`, and `llm`; nothing depends on
`regression`. No layer knows email classification is the only task in use
today — that knowledge lives entirely in `EmailClassificationTaskHandler`
and the golden dataset content.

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

    classDef data fill:#e8f0fe,stroke:#4a6fa5
    classDef phase fill:#fff,stroke:#888
    class PROMPTS,DATASET,ARTIFACTS data
```

**Why this shape matters:** every arrow points one direction. `regression`
can be deleted entirely and `evaluation` still works standalone; `llm` can
gain a new provider without `evaluation` or `regression` changing; a new
task (SQL generation, RAG) is a new `TaskHandler`, not a change to
`EvaluationRunner`.
