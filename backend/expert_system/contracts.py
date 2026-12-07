from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from ..models import (
    ActionType,
    AutomationPolicy,
    ComparisonContext,
    Process,
    Step,
    StepOverride,
    Technology,
)

StepIn = Step
ProcessIn = Process

class ComparisonContextPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    monthly_volume: int | None = Field(default=None, ge=1)
    hourly_cost_rub: float | None = Field(default=None, ge=0)

class ScenarioIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str = Field(min_length=1)
    process_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    note: str | None = None
    comparison_context: ComparisonContextPatch | None = None
    step_overrides: list[StepOverride] = Field(default_factory=list)
