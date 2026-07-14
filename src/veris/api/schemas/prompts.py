"""Prompt version resource schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FewShotExampleResponse(BaseModel):
    """One input/output pair bundled with a prompt version."""

    model_config = ConfigDict(frozen=True)

    input: str = Field(..., description="Example user input.")
    output: str = Field(..., description="Expected model output for the input.")


class PromptSummary(BaseModel):
    """The fields shown for a prompt version in a list."""

    model_config = ConfigDict(frozen=True)

    version: str = Field(..., description="Prompt version identifier, e.g. 'v1'.")
    description: str = Field(..., description="Human-readable summary of this revision.")
    model_name: str = Field(..., description="Target LLM model identifier.")
    temperature: float = Field(..., description="Sampling temperature.")
    max_tokens: int = Field(..., description="Maximum number of tokens to generate.")
    created_at: datetime = Field(..., description="Timezone-aware creation timestamp.")
    few_shot_example_count: int = Field(..., description="Number of bundled few-shot examples.")


class PromptDetail(PromptSummary):
    """Everything shown for a single prompt version, including its full text."""

    system_prompt: str = Field(..., description="The system prompt text.")
    few_shot_examples: list[FewShotExampleResponse] = Field(
        default_factory=list, description="Few-shot examples bundled with this revision."
    )
