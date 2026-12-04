"""Pydantic-контракты из process.schema.json и to_be.schema.json.

Единственный источник моделей входа/выхода: экспертная система и API
проверяют данные этими моделями. error_rate необязателен (None = не задан).
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ActionType(str, Enum):
    """Тип действия этапа — enum из process.schema.json."""

    DATA_ENTRY = "data_entry"
    DOCUMENT_ANALYSIS = "document_analysis"
    RULE_CHECK = "rule_check"
    DATA_LOOKUP = "data_lookup"
    EXPERT_JUDGMENT = "expert_judgment"
    APPROVAL = "approval"
    NOTIFICATION = "notification"
    REPORTING = "reporting"
    OTHER = "other"


class AutomationPolicy(str, Enum):
    """Политика автоматизации: manual_only запрещает автоматизацию."""

    ALLOW = "allow"
    HUMAN_REVIEW = "human_review"
    MANUAL_ONLY = "manual_only"


class Technology(str, Enum):
    """Технологии из to_be.schema.json; manual и none — валидные ответы."""

    MANUAL = "manual"
    RULES_API = "rules_api"
    RPA = "rpa"
    CLASSIC_ML = "classic_ml"
    OCR_LLM_HUMAN_REVIEW = "ocr_llm_human_review"
    LLM_ASSISTANT = "llm_assistant"
    TEMPLATE_AUTOMATION = "template_automation"
    NONE = "none"


class StepIn(BaseModel):
    """Этап процесса As-Is (process.schema.json)."""

    model_config = ConfigDict(extra="forbid")

    step_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    role: str = Field(min_length=1)
    action_type: ActionType
    processing_min: float = Field(ge=0)
    waiting_min: float = Field(ge=0)
    error_rate: float | None = Field(default=None, ge=0, le=1)
    automation_policy: AutomationPolicy
    next_steps: list[str] = Field(default_factory=list)
    description: str | None = None


class ProcessIn(BaseModel):
    """Процесс As-Is (process.schema.json)."""

    model_config = ConfigDict(extra="forbid")

    process_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str | None = None
    monthly_volume: int = Field(ge=1)
    hourly_cost_rub: float = Field(ge=0)
    steps: list[StepIn] = Field(min_length=1, max_length=30)


class StepOverride(BaseModel):
    """Правка одного этапа в сценарии To-Be (to_be.schema.json)."""

    model_config = ConfigDict(extra="forbid")

    step_id: str = Field(min_length=1)
    technology: Technology
    rationale: str = Field(min_length=1)
    processing_min: float | None = Field(default=None, ge=0)
    processing_factor: float | None = Field(default=None, ge=0)
    waiting_min: float | None = Field(default=None, ge=0)
    waiting_factor: float | None = Field(default=None, ge=0)
    processing_assumption: str | None = Field(default=None, min_length=1)
    waiting_assumption: str | None = Field(default=None, min_length=1)
    human_control: str | None = Field(default=None, min_length=1)


class ComparisonContext(BaseModel):
    """Условия сравнения сценариев (объём и ставка)."""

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
    comparison_context: ComparisonContext | None = None
    step_overrides: list[StepOverride] = Field(default_factory=list)
