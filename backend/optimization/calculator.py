"""KPI for a validated linear process, with no intermediate rounding."""

from collections.abc import Mapping
from math import fsum

from backend.models import Metrics, Process

from ._payloads import process_payload


def calculate_metrics(process: Process | Mapping) -> dict[str, float]:
    """Calculate per-case minutes and monthly labor from a process or payload."""
    payload = process_payload(process)
    steps = payload["steps"]
    active_minutes = fsum(step["processing_min"] for step in steps)
    waiting_minutes = fsum(step["waiting_min"] for step in steps)
    monthly_labor_hours = payload["monthly_volume"] * active_minutes / 60

    return Metrics(
        active_minutes=active_minutes,
        waiting_minutes=waiting_minutes,
        cycle_minutes=active_minutes + waiting_minutes,
        monthly_labor_hours=monthly_labor_hours,
        monthly_labor_cost_rub=monthly_labor_hours * payload["hourly_cost_rub"],
    ).model_dump()
