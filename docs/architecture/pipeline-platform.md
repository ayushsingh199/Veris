# CI/CD Integration and SCM Platform

`veris.pipeline` orchestrates every earlier phase — `EvaluationRunner`,
`RegressionEngine`, `ReportBuilder`, `NotificationDispatcher`, `RunStore`
— into one ordered run, then reports the outcome back to a source control
platform. Nothing here recomputes a metric, a regression rule, a chart, or
a notification; the pipeline only orchestrates, and reporting back to
GitHub is composed one layer above the pipeline itself, never inside it.

## Pipeline flow

```mermaid
flowchart TB
    CONTEXT["PipelineContext<br/>(task, branch, commit_sha, pr_number)"] --> P1

    subgraph STEPS["Pipeline.run() — steps in dependency order"]
        P1["LoadPromptStep<br/>(required)"] --> P2["LoadDatasetStep<br/>(required)"]
        P2 --> P3["EvaluationStep<br/>(required)<br/>wraps EvaluationRunner"]
        P3 --> P4["RegressionStep<br/>(required)<br/>wraps RegressionEngine"]
        P4 --> P5["PersistenceStep<br/>(optional)<br/>wraps RunStore"]
        P5 --> P6["ReportingStep<br/>(optional)<br/>wraps ReportBuilder"]
        P6 --> P7["NotificationStep<br/>(optional)<br/>wraps NotificationDispatcher"]
    end

    P7 --> RESULT["PipelineResult<br/>(status, exit_code, context, step_results)"]
    RESULT --> EP["EvaluationPipeline<br/>applies MergePolicy to the RegressionResult"]
    EP --> FINAL["Final PipelineResult<br/>SUCCESS / REGRESSION_DETECTED / BLOCKED / FAILED"]

    classDef port fill:#fff4e5,stroke:#c98a1f
    class P1,P2,P3,P4,P5,P6,P7 port
```

**Why required vs. optional determines the outcome, not just whether a
step ran:** a required step's failure halts every remaining step (each
recorded `SKIPPED`) and the run is `FAILED`. An optional step's failure
is recorded but the pipeline keeps going — if everything else succeeds,
the outcome is `PARTIAL` rather than `SUCCESS`. This is what "partial
failure recovery" (Part B) means concretely: a broken `ReportingStep`
never prevents `NotificationStep` from alerting on a real regression.

## SCM abstraction

```mermaid
flowchart LR
    RESULT["PipelineResult"] --> MAIN["veris.pipeline.__main__<br/>(the one place both<br/>pipeline + SCM are known)"]
    MAIN --> RENDER["render_pr_comment()<br/>(pure function, Markdown out)"]
    MAIN --> PORT

    subgraph PORT["SCMProvider — 4 operations, no 5th 'block merge' method"]
        COMMENT["post_pr_comment()"]
        STATUS["set_commit_status()"]
        CHECK["create_check_run()"]
        SUMMARY["set_workflow_summary()"]
    end

    RENDER -.->|"body"| COMMENT
    RENDER -.->|"summary"| CHECK

    PORT --> GH["GitHubProvider<br/>(httpx REST client, today)"]
    PORT --> MOCK["MockSCMProvider<br/>(tests only)"]
    PORT -.->|"same 4 methods"| FUTURE["GitLabProvider / AzureDevOpsProvider<br/>(not yet implemented)"]

    classDef port fill:#fff4e5,stroke:#c98a1f
    class COMMENT,STATUS,CHECK,SUMMARY port
```

**Why merge blocking isn't a fifth `SCMProvider` method:** it's the
natural consequence of a check run's `conclusion` or a commit status's
`state` being set to a failing value — exactly how GitHub (and GitLab,
and Azure DevOps) branch protection actually works today. Keeping it that
way is what keeps `SCMProvider` a genuinely swappable four-method port
instead of quietly encoding GitHub's specific semantics into the
interface. `GitHubProvider` never raises for a delivery failure — every
operation but `set_workflow_summary` reports
`SCMOperationResult(success=False, error=...)` instead, mirroring
`NotificationChannel`'s failure-isolation discipline exactly.
`set_workflow_summary` appends to `$GITHUB_STEP_SUMMARY`, a runner-local
file GitHub Actions provides — not a REST call at all.

## GitHub workflow

```mermaid
flowchart TB
    PR["Pull request<br/>(prompt/dataset/code change)"] --> EVALUATE["evaluate.yml"]
    EVALUATE --> CLI1["python -m veris.pipeline<br/>--pr-number ... --github-token ..."]
    CLI1 --> COMMENT1["PR comment + commit status + check run"]
    CLI1 --> ARTIFACT1["Upload HTML report + run database"]

    MERGE["Merge to main"] --> REPORT["report.yml"]
    REPORT --> CLI2["python -m veris.pipeline<br/>(no --pr-number)"]
    CLI2 --> ARTIFACT2["Republish the latest HTML report"]

    CRON["Scheduled cron"] --> NIGHTLY["nightly.yml"]
    NIGHTLY --> CLI3["python -m veris.pipeline<br/>(regression monitoring)"]
    NIGHTLY --> CLI4["python -m veris.pipeline.drift_check<br/>(scheduled drift detection)"]

    RELEASE["Release published"] --> RELEASEWF["release.yml"]
    RELEASEWF --> CLI5["python -m veris.pipeline<br/>--block-severity WARNING"]

    classDef data fill:#e8f0fe,stroke:#4a6fa5
    class PR,MERGE,CRON,RELEASE data
```

**Why every workflow shells out to the same two CLIs:** `evaluate.yml`,
`report.yml`, `nightly.yml`, and `release.yml` differ only in *trigger*
and *flags* (`--pr-number`, `--block-severity`, presence of
`--github-token`) — none of them embed Python logic beyond argument
assembly. `nightly.yml` runs regression monitoring and drift detection as
two steps in one job, on one runner, so the drift check can read the
exact run history the regression check just persisted without any
cross-job artifact hand-off.

## PR lifecycle

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant GH as GitHub
    participant CLI as veris.pipeline CLI
    participant EP as EvaluationPipeline
    participant SCM as GitHubProvider

    Dev->>GH: Open PR changing prompts/ or golden_dataset/
    GH->>CLI: evaluate.yml triggers
    CLI->>EP: run(PipelineContext)
    EP->>EP: 7 steps: load, evaluate, compare, persist, report, notify
    EP-->>CLI: PipelineResult (status, exit_code)
    CLI->>SCM: post_pr_comment(render_pr_comment(...))
    CLI->>SCM: set_commit_status(...) + create_check_run(...)
    CLI->>SCM: set_workflow_summary(...)
    SCM-->>GH: Comment + status + check + summary visible on the PR

    alt overall_severity is CRITICAL (default MergePolicy)
        GH-->>Dev: Branch protection blocks merge (failing check)
    else PASS or WARNING (or branch is exempt)
        GH-->>Dev: Merge allowed
    end
```

**Why the CLI's exit code is what actually gates the merge:** GitHub
Actions treats a non-zero exit from a `run:` step as a failed job by
default — `ExitCode.MERGE_BLOCKED` (or `PIPELINE_FAILED`) failing the
step is what makes a required check "red" and lets branch protection do
the enforcing. Veris never calls a GitHub "block this PR" API directly;
it only ever sets a status/check and lets the platform's own branch
protection rules react to it, which is exactly what makes the same
mechanism work unmodified on a future non-GitHub provider.
