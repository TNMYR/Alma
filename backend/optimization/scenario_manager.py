"""Apply a To-Be scenario to a fresh copy of the original process."""

from collections.abc import Mapping
from copy import deepcopy

from pydantic import BaseModel

from backend.models import Process

from ._payloads import process_payload, scenario_payload
from .scenario_validator import resolve_step_times, validate_scenario


def apply_scenario(as_is: Process | Mapping, scenario: BaseModel | Mapping) -> dict:
    """Return the To-Be process payload. Keep the As-Is graph and base context."""
    process = process_payload(as_is)
    scenario = scenario_payload(scenario)
    validate_scenario(process, scenario)
    to_be = deepcopy(dict(process))
    overrides = {item["step_id"]: item for item in scenario["step_overrides"]}

    for step in to_be["steps"]:
        override = overrides.get(step["step_id"])
        if override is not None:
            step["processing_min"], step["waiting_min"] = resolve_step_times(step, override)

    return to_be
