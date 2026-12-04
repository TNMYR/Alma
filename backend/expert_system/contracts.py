"""Сценарий To-Be — слой, который нужен только экспертной системе.

Общие модели (этап, процесс, enum'ы, условия сравнения) живут в backend/models.py
и здесь только реэкспортируются под именами, которые ждёт экспертная система.
"""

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

#Пока заменил через алиас, но надо будет заменить StepIn и ProcessIn на просто Step и Process в других файлах где он используется
StepIn = Step
ProcessIn = Process


class ComparisonContextPatch(BaseModel):
    """Условия сравнения внутри сценария: каждое поле необязательно."""

    model_config = ConfigDict(extra="forbid")

    monthly_volume: int | None = Field(default=None, ge=1)
    hourly_cost_rub: float | None = Field(default=None, ge=0)


class ScenarioIn(BaseModel):
    """Сценарий To-Be (to_be.schema.json): правки параметров, не структуры."""

    model_config = ConfigDict(extra="forbid")

    scenario_id: str = Field(min_length=1)
    process_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    note: str | None = None
    comparison_context: ComparisonContextPatch | None = None
    step_overrides: list[StepOverride] = Field(default_factory=list)
