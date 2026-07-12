# Regression Engine

`RegressionEngine.compare()` never recomputes a metric — it only reads
artifacts Phase 5 already wrote. Baseline selection is fully pluggable;
severity is an open-ended rank registry, not a fixed enum.

```mermaid
flowchart TB
    CANDIDATE["candidate_run_id"] --> ENGINE
    TASKNAME["task_name"] --> ENGINE["RegressionEngine.compare()"]

    ENGINE --> STRATEGY["BaselineStrategy.resolve()"]
    STRATEGY -.->|"one of five,<br/>injected via DI"| STRATS

    subgraph STRATS["baseline/ strategies"]
        PREV["PreviousRunStrategy"]
        LATEST["LatestSuccessfulRunStrategy"]
        NAMED["NamedBaselineStrategy"]
        BEST["BestAccuracyStrategy"]
        SPECIFIC["SpecificRunStrategy"]
    end

    STRATS --> HISTORY["RunHistoryRepository<br/>(ArtifactRunHistoryRepository)"]
    HISTORY --> ARTIFACTS[("artifacts/&lt;run_id&gt;/<br/>task.json + summary.json")]

    STRATEGY --> REFERENCE["BaselineReference<br/>(resolved_run_id)"]
    REFERENCE --> LOAD["ArtifactRepository.load_result()<br/>for baseline + candidate"]
    LOAD --> DIFF["DiffEngine.diff()"]

    DIFF --> COMPARISON["RunComparison<br/>(metric deltas, new/resolved/<br/>unchanged failures, regression score)"]

    COMPARISON --> RULES["RegressionRule.evaluate()<br/>for each configured rule"]
    RULES -.->|"self-registered,<br/>configurable thresholds"| RULESET

    subgraph RULESET["rules/ plugins"]
        ACC["AccuracyDropRule"]
        LAT["LatencyIncreaseRule"]
        COST["CostIncreaseRule"]
        SUM["SummaryScoreDropRule"]
        TOK["TokenSpikeRule"]
    end

    RULES --> RESULTS["list[RuleResult]"]
    RESULTS --> SEVERITY["combine_severities()<br/>(rank registry: PASS < WARNING < CRITICAL)"]
    SEVERITY --> FINAL["RegressionResult<br/>(comparison + rule_results + summary)"]

    classDef port fill:#fff4e5,stroke:#c98a1f
    class STRATEGY,RULES,HISTORY port
```

**Failure isolation carries through here too:** a `RegressionRule` that
raises is logged and skipped, exactly like a failing `Metric` in Phase 5 —
one bad rule doesn't invalidate the whole comparison.
