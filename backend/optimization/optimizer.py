"""Pick improvements from explicit, independently applicable step candidates."""

from collections.abc import Iterable, Mapping
from copy import deepcopy

from backend.models import Process, StepOverride

from ._payloads import process_payload
from .scenario_validator import resolve_step_times, validate_scenario


def optimize_scenario(
    as_is: Process | Mapping,
    candidates: Iterable[StepOverride | Mapping],
    *,
    scenario_id: str,
    name: str = "Сценарий оптимизации",
) -> dict:
    """Minimize active minutes, then cycle minutes, over non-worsening options.

    Candidates use the step_overrides schema and carry their own assumptions.
    Each step can retain its original times. Exact ties keep the first candidate.
    """
    as_is = process_payload(as_is)
    scenario = {
        "scenario_id": scenario_id,
        "process_id": as_is["process_id"],
        "name": name,
        "step_overrides": [],
    }
    steps = {step["step_id"]: step for step in as_is["steps"]}
    selected = {}

    for candidate in candidates:
        if isinstance(candidate, StepOverride):
            override = candidate.model_dump(mode="json", exclude_none=True)
        elif isinstance(candidate, Mapping):
            override = dict(candidate)
        else:
            raise ValueError("candidate must be a step override object")
        validate_scenario(as_is, {**scenario, "step_overrides": [override]})
        step_id = override["step_id"]
        step = steps[step_id]
        baseline = (step["processing_min"], step["processing_min"] + step["waiting_min"])
        active, waiting = resolve_step_times(step, override)
        score = (active, active + waiting)

        if score == baseline or score[0] > baseline[0] or score[1] > baseline[1]:
            continue
        if step_id not in selected or score < selected[step_id][0]:
            selected[step_id] = (score, override)

    scenario["step_overrides"] = [
        deepcopy(selected[step_id][1]) for step_id in steps if step_id in selected
    ]
    if scenario["step_overrides"]:
        scenario["note"] = "Оценка эффекта основана на допущениях к выбранным изменениям."
    else:
        scenario["note"] = (
            "Исходные параметры сохранены. Ни один переданный вариант не сокращает "
            "активное время или цикл при сохранении либо улучшении второго показателя."
        )
    validate_scenario(as_is, scenario)
    return scenario
