"""Normalize shared Pydantic input models at the optimization boundary."""

from collections.abc import Mapping

from pydantic import BaseModel

from backend.models import Process


def process_payload(process: Process | Mapping) -> Mapping:
    if isinstance(process, Process):
        return process.model_dump(mode="json", exclude_unset=True)
    return process


def scenario_payload(scenario: BaseModel | Mapping) -> Mapping:
    if isinstance(scenario, BaseModel):
        return scenario.model_dump(mode="json", exclude_none=True)
    if not isinstance(scenario, Mapping):
        raise ValueError("scenario must be an object")
    return scenario
