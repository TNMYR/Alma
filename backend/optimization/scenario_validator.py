"""Validate To-Be scenarios against the published schema and process policies."""

import json
from collections.abc import Mapping
from functools import lru_cache
from math import isfinite
from pathlib import Path

from jsonschema import Draft202012Validator
from pydantic import BaseModel

from backend.api.validator import validate_graph
from backend.models import AutomationPolicy, Process, Technology

from ._payloads import process_payload, scenario_payload


MANUAL_TECHNOLOGIES = frozenset({Technology.MANUAL, Technology.NONE})


@lru_cache(maxsize=1)
def _schema_validator() -> Draft202012Validator:
    path = Path(__file__).resolve().parents[2] / "docs" / "to_be.schema.json"
    return Draft202012Validator(json.loads(path.read_text(encoding="utf-8")))


def resolve_step_times(step: Mapping, override: Mapping) -> tuple[float, float]:
    """Resolve both time fields from their original As-Is values."""
    return (
        _resolve_minutes(step, override, "processing"),
        _resolve_minutes(step, override, "waiting"),
    )


def _resolve_minutes(step: Mapping, override: Mapping, field: str) -> float:
    minutes = f"{field}_min"
    factor = f"{field}_factor"
    if minutes in override:
        return override[minutes]
    if factor in override:
        return step[minutes] * override[factor]
    return step[minutes]


def validate_scenario(as_is: Process | Mapping, scenario: BaseModel | Mapping) -> None:
    """Raise ValueError for an invalid scenario or an invalid As-Is graph."""
    as_is = process_payload(as_is)
    scenario = scenario_payload(scenario)
    error = next(_schema_validator().iter_errors(dict(scenario)), None)
    if error is not None:
        location = ".".join(map(str, error.absolute_path)) or "scenario"
        if error.validator == "not":
            fields = ", ".join(error.schema["not"]["required"])
            raise ValueError(f"{location}: specify only one of {fields}")
        raise ValueError(f"{location}: {error.message}")

    validate_graph(as_is)
    if scenario["process_id"] != as_is["process_id"]:
        raise ValueError("scenario.process_id must match the As-Is process_id")

    for field, value in scenario.get("comparison_context", {}).items():
        if not isfinite(value):
            raise ValueError(f"comparison_context.{field} must be finite")

    steps = {step["step_id"]: step for step in as_is["steps"]}
    seen = set()
    for override in scenario["step_overrides"]:
        step_id = override["step_id"]
        if step_id not in steps:
            raise ValueError(f"Unknown step_id: {step_id}")
        if step_id in seen:
            raise ValueError(f"Duplicate step_id: {step_id}")
        seen.add(step_id)
        _validate_step(steps[step_id], override)


def _validate_step(step: Mapping, override: Mapping) -> None:
    step_id = step["step_id"]
    if not override["rationale"].strip():
        raise ValueError(f"{step_id}: rationale must explain the technology choice")
    active, waiting = resolve_step_times(step, override)
    if not isfinite(active) or not isfinite(waiting):
        raise ValueError(f"{step_id}: resolved times must be finite")

    for field in ("processing", "waiting"):
        if f"{field}_min" in override or f"{field}_factor" in override:
            assumption = f"{field}_assumption"
            if not override[assumption].strip():
                raise ValueError(f"{step_id}: {assumption} must explain the time change")

    policy = step["automation_policy"]
    automated = override["technology"] not in MANUAL_TECHNOLOGIES
    if policy == AutomationPolicy.MANUAL_ONLY:
        if automated:
            raise ValueError(f"{step_id}: manual_only allows only manual or none")
        if active < step["processing_min"]:
            raise ValueError(f"{step_id}: manual_only processing_min cannot be reduced")
    if (
        policy == AutomationPolicy.HUMAN_REVIEW
        and automated
        and not override.get("human_control", "").strip()
    ):
        raise ValueError(f"{step_id}: human_review requires human_control")
