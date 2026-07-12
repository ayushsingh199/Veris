# Evaluation Pipeline

What happens inside a single `EvaluationRunner.run(task)` call. Everything
right of `TaskHandler` is generic — it never imports anything specific to
email classification.

```mermaid
sequenceDiagram
    participant Caller
    participant Runner as EvaluationRunner
    participant Handler as TaskHandler
    participant Prompt as PromptLoader
    participant Factory as LLMFactory
    participant Exec as PredictionExecutor
    participant LLM as LLMClient (provider)
    participant Metric as Metric plugins
    participant Store as ArtifactRepository

    Caller->>Runner: run(task)
    Runner->>Handler: get_task_handler(task.task_name)
    Runner->>Prompt: load(task.prompt_version) or load_latest()
    Runner->>Handler: load_dataset(task.dataset_version)
    Runner->>Factory: create(task.provider)
    Factory-->>Runner: LLMClient instance

    loop each batch (bounded by batch_size)
        loop each record (bounded by concurrency)
            Exec->>Handler: build_request(record, prompt, task.model)
            Exec->>LLM: complete(request)
            LLM-->>Exec: CompletionResponse or LLMError
            Note over Exec: failure isolated into a<br/>PredictionRecord.error, run continues
        end
    end
    Exec-->>Runner: list[PredictionRecord]

    loop each task.metrics entry
        Runner->>Metric: evaluate(predictions, task)
        Note over Runner,Metric: a failing metric is logged<br/>and skipped, not fatal
    end

    Runner->>Store: save(EvaluationResult)
    Store-->>Caller: predictions.json, metrics.json,<br/>summary.json, metadata.json, logs.txt
```

**Failure isolation is deliberate at two levels:** one bad record never
aborts the batch (`PredictionExecutor`), and one misbehaving metric never
aborts the run (`EvaluationRunner._run_metrics`). Setup failures — unknown
task, missing prompt, missing dataset, unregistered provider — are the
exception: those fail immediately, before any prediction is attempted,
since there's no partial result worth producing.
