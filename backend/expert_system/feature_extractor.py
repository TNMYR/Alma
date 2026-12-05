"""Признаки этапа и процесса.

Рубли здесь валюта не считают, кроме оценки окупаемости этапа
(``potential_rub``): это та же формула CALCULATION_RULES, но для порога
«не оптимизировать любой ценой». KPI процесса считается в analyzer.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .thresholds import (
    BALANCED_ACTIVE_LIMIT_MIN,
    BALANCED_WAITING_LIMIT_MIN,
    ESTIMATE_REDUCTION_SHARE,
    FAST_STEP_MIN,
    HIGH_ERROR_RATE,
    LOW_ERROR_RATE,
    MIN_MONTHLY_SAVING_RUB,
    MINOR_SHARE_THRESHOLD,
    SHARE_BOTTLENECK_THRESHOLD,
    WAITING_BOTTLENECK_MIN,
    ACTIVE_BOTTLENECK_MIN,
)


@dataclass(frozen=True)
class StepMetrics:
    """Признаки этапа для детектора проблем."""

    step_id: str
    name: str
    role: str
    action_type: str
    automation_policy: str
    next_steps: list[str]
    processing_min: float
    waiting_min: float
    error_rate: float | None
    monthly_volume: int
    hourly_cost_rub: float

    # доли от процесса
    share_active: float
    share_waiting: float
    share_cycle: float

    is_waiting_bottleneck: bool
    is_active_bottleneck: bool
    is_high_error: bool
    is_bottleneck: bool

    potential_rub: float
    is_fast: bool
    is_low_error: bool
    is_minor_share: bool
    # «Сервис» — машинное время, не труд сотрудника
    is_service: bool


@dataclass(frozen=True)
class ProcessFeatures:
    """Признаки процесса и KPI As-Is по формулам CALCULATION_RULES.md."""

    process_id: str
    name: str
    monthly_volume: int
    hourly_cost_rub: float
    steps: list[StepMetrics]

    active_minutes: float
    waiting_minutes: float
    cycle_minutes: float
    monthly_labor_hours: float
    monthly_labor_cost_rub: float

    bottleneck_step_ids: list[str]
    total_potential_rub: float

    is_balanced: bool
    balanced_reason: str


def _share(value: float, total: float) -> float:
    return value / total if total else 0.0


def extract(process: dict[str, Any]) -> ProcessFeatures:
    """Построить признаки этапов; вход — dict по process.schema.json."""
    process_id = str(process.get("process_id", ""))
    name = str(process.get("name", ""))
    monthly_volume = int(process.get("monthly_volume", 0))
    hourly_cost_rub = float(process.get("hourly_cost_rub", 0.0))
    raw_steps = list(process.get("steps") or [])

    active_minutes = 0.0
    waiting_minutes = 0.0
    steps: list[StepMetrics] = []
    parsed: list[tuple[dict[str, Any], float, float, float | None]] = []

    for raw in raw_steps:
        processing = float(raw.get("processing_min", 0.0))
        waiting = float(raw.get("waiting_min", 0.0))
        error_rate = raw.get("error_rate")
        error_value = float(error_rate) if error_rate is not None else None
        active_minutes += processing
        waiting_minutes += waiting
        parsed.append((raw, processing, waiting, error_value))

    cycle_minutes = active_minutes + waiting_minutes
    monthly_labor_hours = monthly_volume * active_minutes / 60
    monthly_labor_cost_rub = monthly_labor_hours * hourly_cost_rub

    for raw, processing, waiting, error_value in parsed:
        share_active = _share(processing, active_minutes)
        share_waiting = _share(waiting, waiting_minutes)
        share_cycle = _share(processing + waiting, cycle_minutes)

        is_waiting_bottleneck = waiting >= WAITING_BOTTLENECK_MIN
        # «Доля в цикле» тоже сигнал трудоёмкости, если сам этап не совсем
        # короткий ((processing, waiting) = FAST_STEP_MIN в thresholds).
        is_active_bottleneck = processing >= ACTIVE_BOTTLENECK_MIN or (
            share_cycle >= SHARE_BOTTLENECK_THRESHOLD
            and processing + waiting > FAST_STEP_MIN
        )
        is_high_error = error_value is not None and error_value > HIGH_ERROR_RATE
        is_service = str(raw.get("role", "")).strip().lower() == "сервис"

        potential_rub = (
            0.0
            if is_service
            else processing * ESTIMATE_REDUCTION_SHARE * monthly_volume / 60 * hourly_cost_rub
        )

        steps.append(
            StepMetrics(
                step_id=str(raw.get("step_id", "")),
                name=str(raw.get("name", "")),
                role=str(raw.get("role", "")),
                action_type=str(raw.get("action_type", "")),
                automation_policy=str(raw.get("automation_policy", "")),
                next_steps=list(raw.get("next_steps") or []),
                processing_min=processing,
                waiting_min=waiting,
                error_rate=error_value,
                monthly_volume=monthly_volume,
                hourly_cost_rub=hourly_cost_rub,
                share_active=share_active,
                share_waiting=share_waiting,
                share_cycle=share_cycle,
                is_waiting_bottleneck=is_waiting_bottleneck,
                is_active_bottleneck=is_active_bottleneck,
                is_high_error=is_high_error,
                is_bottleneck=is_waiting_bottleneck or is_active_bottleneck or is_high_error,
                potential_rub=potential_rub,
                is_fast=processing <= FAST_STEP_MIN,
                is_low_error=error_value is not None and error_value <= LOW_ERROR_RATE,
                is_minor_share=share_cycle <= MINOR_SHARE_THRESHOLD,
                is_service=is_service,
            )
        )

    bottleneck_step_ids = [s.step_id for s in steps if s.is_bottleneck]
    total_potential_rub = sum(s.potential_rub for s in steps)

    balanced_reason = ""
    is_balanced = False
    if not bottleneck_step_ids and total_potential_rub <= MIN_MONTHLY_SAVING_RUB:
        if (
            active_minutes <= BALANCED_ACTIVE_LIMIT_MIN
            and waiting_minutes <= BALANCED_WAITING_LIMIT_MIN
        ):
            is_balanced = True
            balanced_reason = (
                f"Активное время {active_minutes:g} мин и ожидание "
                f"{waiting_minutes:g} мин в пределах порогов; значимых проблем нет."
            )

    return ProcessFeatures(
        process_id=process_id,
        name=name,
        monthly_volume=monthly_volume,
        hourly_cost_rub=hourly_cost_rub,
        steps=steps,
        active_minutes=active_minutes,
        waiting_minutes=waiting_minutes,
        cycle_minutes=cycle_minutes,
        monthly_labor_hours=monthly_labor_hours,
        monthly_labor_cost_rub=monthly_labor_cost_rub,
        bottleneck_step_ids=bottleneck_step_ids,
        total_potential_rub=total_potential_rub,
        is_balanced=is_balanced,
        balanced_reason=balanced_reason,
    )
