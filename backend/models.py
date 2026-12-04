from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ActionType(str, Enum):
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
    ALLOW = "allow"
    HUMAN_REVIEW = "human_review"
    MANUAL_ONLY = "manual_only"


class Technology(str, Enum):
    MANUAL = "manual"
    NONE = "none"
    RULES_API = "rules_api"
    RPA = "rpa"
    TEMPLATE_AUTOMATION = "template_automation"
    CLASSIC_ML = "classic_ml"
    OCR_LLM_HUMAN_REVIEW = "ocr_llm_human_review"
    LLM_ASSISTANT = "llm_assistant"


# Этап процесса
class Step(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    step_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    role: str = Field(min_length=1)
    action_type: ActionType
    processing_min: float = Field(ge=0, allow_inf_nan=False)
    waiting_min: float = Field(ge=0, allow_inf_nan=False)
    error_rate: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    automation_policy: AutomationPolicy
    next_steps: list[str]
    description: str | None = None


# Процесс As-Is
class Process(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    process_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str | None = None
    monthly_volume: int = Field(ge=1)
    hourly_cost_rub: float = Field(ge=0, allow_inf_nan=False)
    steps: list[Step] = Field(min_length=1, max_length=30)


# KPI одного состояния
class Metrics(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    active_minutes: float = Field(ge=0, allow_inf_nan=False)
    waiting_minutes: float = Field(ge=0, allow_inf_nan=False)
    cycle_minutes: float = Field(ge=0, allow_inf_nan=False)
    monthly_labor_hours: float = Field(ge=0, allow_inf_nan=False)
    monthly_labor_cost_rub: float = Field(ge=0, allow_inf_nan=False)


# Изменение этапа в To-Be
class StepOverride(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step_id: str = Field(min_length=1)
    technology: Technology
    rationale: str = Field(min_length=1)
    processing_min: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    processing_factor: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    waiting_min: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    waiting_factor: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    processing_assumption: str | None = None
    waiting_assumption: str | None = None
    human_control: str | None = None


# Разница As-Is -> To-Be
class Savings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    active_saved_per_case_min: float = Field(allow_inf_nan=False)
    cycle_saved_per_case_min: float = Field(allow_inf_nan=False)
    monthly_labor_hours_saved: float = Field(allow_inf_nan=False)
    gross_labor_saving_rub_per_month: float = Field(allow_inf_nan=False)
    active_reduction_percent: float | None = Field(default=None, allow_inf_nan=False)
    cycle_reduction_percent: float | None = Field(default=None, allow_inf_nan=False)


# Условия сравнения
class ComparisonContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    monthly_volume: int = Field(ge=1)
    hourly_cost_rub: float = Field(ge=0, allow_inf_nan=False)


# Разница по одному этапу
class StepDelta(Savings):
    waiting_saved_per_case_min: float = Field(allow_inf_nan=False)


# Результат по одному этапу
class StepEffect(StepOverride):
    as_is: Metrics
    to_be: Metrics
    delta: StepDelta


# Сравнение As-Is / To-Be
class ComparisonResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    as_is: Metrics
    to_be: Metrics
    delta: Savings
    comparison_context: ComparisonContext


# Сравнение с детализацией по этапам
class EffectResult(ComparisonResult):
    steps: list[StepEffect] = Field(default_factory=list)