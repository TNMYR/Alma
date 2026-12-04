"""Apply a To-Be scenario to a fresh copy of the original process."""

from collections.abc import Mapping
from copy import deepcopy

from .scenario_validator import resolve_step_times, validate_scenario


def apply_scenario(as_is: Mapping, scenario: Mapping) -> dict:
    """Return the To-Be process payload. Keep the As-Is graph and base context."""
    validate_scenario(as_is, scenario)
    to_be = deepcopy(dict(as_is))
    overrides = {item["step_id"]: item for item in scenario["step_overrides"]}

    for step in to_be["steps"]:
        override = overrides.get(step["step_id"])
        if override is not None:
            step["processing_min"], step["waiting_min"] = resolve_step_times(step, override)

    return to_be
