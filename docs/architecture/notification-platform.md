# Notification Platform

`veris.notifications` turns Veris from a passive reporting tool into an
active monitoring one. It consumes the same plain models every other
phase already produces — `RegressionResult`, `RunMetadata` from `RunStore`
history — and never recomputes a metric or a regression rule. Nothing in
this package is Slack-specific: every provider implements
`NotificationChannel`, and `NotificationMessage` carries no vendor
formatting at all.

## Alert lifecycle

```mermaid
flowchart TB
    RUN["RunMetadata<br/>(from RunStore history)"] --> CONTEXT
    REGRESSION["RegressionResult<br/>(from RegressionEngine.compare(), optional)"] --> CONTEXT
    DRIFT["DriftResult<br/>(from DriftEngine.analyze(), optional)"] --> CONTEXT["AlertContext"]

    CONTEXT --> EVALUATOR["AlertEvaluator.evaluate()"]
    EVALUATOR --> POLICIES
    subgraph POLICIES["policies/ — 5 independent AlertPolicy plugins"]
        REG_P["RegressionAlertPolicy<br/>(comparison magnitude)"]
        SEV_P["SeverityAlertPolicy<br/>(engine's own verdict)"]
        LAT_P["LatencyAlertPolicy<br/>(absolute threshold)"]
        COST_P["CostAlertPolicy<br/>(absolute threshold)"]
        DRIFT_P["DriftAlertPolicy<br/>(trend threshold)"]
    end

    POLICIES --> DECISIONS["list[AlertDecision]"]
    DECISIONS --> SEVERITY["combine_severities()<br/>(same rank registry as Phase 6)"]
    SEVERITY --> TEMPLATE["NotificationTemplate.render()<br/>(RegressionTemplate / SlowDriftWarningTemplate / ...)"]
    TEMPLATE --> MESSAGE["NotificationMessage<br/>(presentation-neutral)"]
    MESSAGE --> DISPATCHER["NotificationDispatcher.dispatch()"]
    DISPATCHER --> DEDUP{"Deduplicator.should_send()?"}
    DEDUP -->|"suppressed"| STOP(("no channel contacted"))
    DEDUP -->|"allowed"| CHANNELS

    subgraph CHANNELS["channels/ — fan-out, failures isolated"]
        CONSOLE["ConsoleChannel"]
        SLACK["SlackChannel"]
        WEBHOOK["WebhookChannel"]
        MOCK["MockChannel (tests only)"]
    end

    CHANNELS --> RESULTS["list[NotificationResult]"]

    classDef port fill:#fff4e5,stroke:#c98a1f
    class EVALUATOR,DISPATCHER,DEDUP port
```

**Why a policy that raises never breaks alerting:** `AlertEvaluator`
wraps each `AlertPolicy.evaluate()` call in the same try/except-log-skip
pattern `RegressionEngine._evaluate_rules` already established — one
broken policy is dropped, not fatal. The overall severity is computed
with the exact same `combine_severities()` function from
`veris.regression.severity`, so notification severity and regression
severity are never two different concepts wearing the same three names.

## Drift detection pipeline

```mermaid
flowchart LR
    HISTORY["list[RunMetadata]<br/>(RunStore.query_runs() / list_runs())"] --> ANALYZE["DriftEngine.analyze()"]
    ANALYZE --> FILTER["filter to runs reporting<br/>the target metric, sort by started_at"]
    FILTER --> WINDOWS["split into recent window<br/>vs. previous window"]
    WINDOWS --> AVERAGES["moving average per window<br/>(statistics.mean)"]
    AVERAGES --> CHANGE["percent_change =<br/>(recent - previous) / previous"]
    CHANGE --> CLASSIFY["_classify_trend()"]
    CLASSIFY --> TREND["trend: improving | degrading | stable"]
    CLASSIFY --> DEGRADING["is_degrading: bool<br/>(trend AND magnitude past threshold)"]
    TREND --> RESULT["DriftResult"]
    DEGRADING --> RESULT

    RESULT -.->|"named wrappers"| WRAPPERS["analyze_accuracy() / analyze_latency() / analyze_cost()"]

    classDef port fill:#fff4e5,stroke:#c98a1f
    class ANALYZE port
```

**Why `DriftEngine` never touches a database:** it takes `list[RunMetadata]`
in and returns a `DriftResult` out — the same shape `RunStore.query_runs()`
already returns, and the same "pure computation over already-loaded data"
contract `DiffEngine` (Phase 6) follows. `trend` and `is_degrading` are
deliberately separate: a small wobble is classified as `"degrading"` as
soon as it points the wrong way, but `is_degrading` (the field
`DriftAlertPolicy` actually reacts to) only trips once the change clears
`degradation_threshold` — noise doesn't page anyone.

## Notification flow (deduplication and digesting)

```mermaid
sequenceDiagram
    participant Caller
    participant Dispatcher as NotificationDispatcher
    participant Dedup as Deduplicator
    participant Channels

    Caller->>Dispatcher: dispatch(message)
    Dispatcher->>Dedup: should_send(message)?
    alt within cooldown or over rate limit
        Dedup-->>Dispatcher: False
        Dispatcher-->>Caller: [] (no channel contacted)
    else allowed
        Dedup-->>Dispatcher: True
        Dispatcher->>Dedup: record_sent(message)
        par fan out concurrently
            Dispatcher->>Channels: send(message)
        end
        Channels-->>Dispatcher: NotificationResult (per channel)
        Dispatcher-->>Caller: list[NotificationResult]
    end

    Note over Caller,Dedup: Separately: build_digest() folds many<br/>RegressionResults into one NotificationDigest,<br/>rendered once via DailySummaryTemplate —<br/>volume control, distinct from Dedup's repeat control.
```

**Two different anti-spam mechanisms, on purpose:** `Deduplicator`
(cooldown + rate limit, keyed by `NotificationMessage.dedup_key`) stops
the *same* alert firing again too soon. `build_digest()` (Part G) stops
*many different* alerts from becoming many different messages — it folds
a task's recent comparisons into one `NotificationDigest`, rendered once
via `DailySummaryTemplate`. Repeated regressions don't need repeated
notifications for either reason, but the reasons are different, so the
mechanisms are separate and composable.
