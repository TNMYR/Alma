"""Контракты process.schema.json / to_be.schema.json (Pydantic)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.expert_system import ProcessIn, ScenarioIn, SignalKind
from backend.tests.conftest import load_process


@pytest.mark.parametrize("process_id", ["P001", "P002", "P003"])
def test_reference_processes_are_valid(process_id):
    ProcessIn.model_validate(load_process(process_id))


def test_missing_error_rate_is_allowed():
    model = ProcessIn.model_validate(load_process("P001"))
    assert all(step.error_rate is not None for step in model.steps)


def test_negative_duration_is_rejected_with_path():
    data = load_process("P001")
    data["steps"][0]["processing_min"] = -1
    with pytest.raises(ValidationError) as info:
        ProcessIn.model_validate(data)
    error = info.value.errors()[0]
    assert error["loc"][:1] == ("steps",)
    assert "processing_min" in ".".join(str(p) for p in error["loc"])


def test_unknown_action_type_and_extra_keys_are_rejected():
    data = load_process("P001")
    data["steps"][0]["action_type"] = "telepathy"
    with pytest.raises(ValidationError):
        ProcessIn.model_validate(data)

    data = load_process("P001")
    data["steps"][0]["магия"] = True
    with pytest.raises(ValidationError):
        ProcessIn.model_validate(data)


def test_error_rate_is_bounded():
    data = load_process("P001")
    data["steps"][0]["error_rate"] = 1.5
    with pytest.raises(ValidationError):
        ProcessIn.model_validate(data)


def test_scenario_accepts_explicit_factor_with_assumption():
    scenario = ScenarioIn.model_validate(
        {
            "scenario_id": "S",
            "process_id": "P001",
            "name": "проверка",
            "step_overrides": [
                {
                    "step_id": "s2",
                    "technology": "ocr_llm_human_review",
                    "rationale": "OCR + проверка человека",
                    "processing_factor": 0.5,
                    "processing_assumption": "Половина ручного переноса снимается",
                    "human_control": "Сотрудник подтверждает поля",
                }
            ],
        }
    )
    override = scenario.step_overrides[0]
    assert override.processing_factor == 0.5
    assert override.human_control


def test_signal_kind_matches_to_be_terms():
    assert [s.value for s in SignalKind] == [
        "waiting_bottleneck",
        "active_bottleneck",
        "share_bottleneck",
        "quality_errors",
        "simplification_potential",
    ]
