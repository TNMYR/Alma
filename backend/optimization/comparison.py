"""Compare an As-Is snapshot with a scenario under shared assumptions."""

from collections.abc import Mapping

from pydantic import BaseModel

from backend.models import ComparisonContext, ComparisonResult, Process, Savings

from ._payloads import process_payload, scenario_payload
from .calculator import calculate_metrics
from .scenario_manager import apply_scenario


def compare_scenarios(as_is: Process | Mapping, scenario: BaseModel | Mapping) -> dict:
    """Return As-Is and To-Be metrics, savings and the effective comparison context."""
    as_is = process_payload(as_is)
    scenario = scenario_payload(scenario)
    to_be = apply_scenario(as_is, scenario)
    context = ComparisonContext.model_validate({
        "monthly_volume": as_is["monthly_volume"],
        "hourly_cost_rub": as_is["hourly_cost_rub"],
        **scenario.get("comparison_context", {}),
    })
    assumptions = context.model_dump()
    before = calculate_metrics({**as_is, **assumptions})
    after = calculate_metrics({**to_be, **assumptions})

    return ComparisonResult.model_validate({
        "as_is": before,
        "to_be": after,
        "delta": calculate_savings(before, after),
        "comparison_context": context,
    }).model_dump()


def calculate_savings(before: Mapping, after: Mapping) -> dict[str, float | None]:
    """Calculate differences between metrics measured under the same context."""
    active_saved = before["active_minutes"] - after["active_minutes"]
    cycle_saved = before["cycle_minutes"] - after["cycle_minutes"]
    hours_saved = before["monthly_labor_hours"] - after["monthly_labor_hours"]
    gross_saving = before["monthly_labor_cost_rub"] - after["monthly_labor_cost_rub"]

    return Savings(
        active_saved_per_case_min=active_saved,
        cycle_saved_per_case_min=cycle_saved,
        monthly_labor_hours_saved=hours_saved,
        gross_labor_saving_rub_per_month=gross_saving,
        active_reduction_percent=_reduction_percent(active_saved, before["active_minutes"]),
        cycle_reduction_percent=_reduction_percent(cycle_saved, before["cycle_minutes"]),
    ).model_dump()


def _reduction_percent(saved: float, original: float) -> float | None:
    return saved / original * 100 if original > 0 else None
