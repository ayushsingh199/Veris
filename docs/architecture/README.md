# Veris Architecture

Diagrams covering the system as of Phase 6. Rendered natively by GitHub —
no external tooling required.

1. [Overall Architecture](overall-architecture.md) — how the six subsystems (`prompts`, `golden_dataset`, `llm`, `evaluation`, `regression`) fit together, phase by phase.
2. [Evaluation Pipeline](evaluation-pipeline.md) — what happens inside `EvaluationRunner.run()`.
3. [Provider Architecture](provider-architecture.md) — how `LLMFactory` and the provider registry keep the LLM layer vendor-agnostic.
4. [Regression Engine](regression-engine.md) — how `RegressionEngine.compare()` resolves a baseline, diffs two runs, and evaluates rules.
5. [Repository Pattern](repository-pattern.md) — the port/adapter pattern used consistently across every subsystem.
