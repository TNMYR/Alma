"""Summarize total and per-step effects of a To-Be scenario."""

from collections.abc import Mapping

from .calculator import calculate_metrics
from .comparison import calculate_savings, compare_scenarios
from .scenario_validator import resolve_step_times


def estimate_effect(as_is: Mapping, scenario: Mapping) -> dict:
    """Return comparison metrics and explain the assumptions for each step."""
    comparison = compare_scenarios(as_is, scenario)
    context = comparison["comparison_context"]
    overrides = {override["step_id"]: override for override in scenario["step_overrides"]}

    details = []
    for step in as_is["steps"]:
        step_id = step["step_id"]
        override = overrides.get(step_id, {})
        active, waiting = resolve_step_times(step, override)
        before = calculate_metrics({**context, "steps": [step]})
        after = calculate_metrics({
            **context,
            "steps": [{"processing_min": active, "waiting_min": waiting}],
        })
        delta = calculate_savings(before, after)
        delta["waiting_saved_per_case_min"] = before["waiting_minutes"] - after["waiting_minutes"]

        default_technology = "manual" if step["automation_policy"] == "manual_only" else "none"
        details.append({
            "technology": default_technology,
            "rationale": "Исходные параметры этапа сохранены.",
            **override,
            "step_id": step_id,
            "as_is": before,
            "to_be": after,
            "delta": delta,
        })
    return {**comparison, "steps": details}
