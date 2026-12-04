"""KPI for a validated linear process, with no intermediate rounding."""

from collections.abc import Mapping
from math import fsum


def calculate_metrics(process: Mapping) -> dict[str, float]:
    """Calculate per-case minutes and monthly labor from a process payload."""
    steps = process["steps"]
    active_minutes = fsum(step["processing_min"] for step in steps)
    waiting_minutes = fsum(step["waiting_min"] for step in steps)
    monthly_labor_hours = process["monthly_volume"] * active_minutes / 60

    return {
        "active_minutes": active_minutes,
        "waiting_minutes": waiting_minutes,
        "cycle_minutes": active_minutes + waiting_minutes,
        "monthly_labor_hours": monthly_labor_hours,
        "monthly_labor_cost_rub": monthly_labor_hours * process["hourly_cost_rub"],
    }
