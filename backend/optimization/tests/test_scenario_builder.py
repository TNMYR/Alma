import json
from pathlib import Path

import pytest

from backend.expert_system.analyzer import analyze
from backend.optimization.comparison import compare_scenarios
from backend.optimization.scenario_builder import build_recommended_scenario
from backend.optimization.scenario_validator import validate_scenario


ROOT = Path(__file__).resolve().parents[3]


def load_process(process_id):
    return json.loads((ROOT / "data" / "processes" / f"{process_id}.json").read_text(encoding="utf-8"))


def recommendations(process):
    return analyze(process)["recommendations"]["recommendations"]


@pytest.mark.parametrize("process_id", ["P001", "P002", "P003"])
def test_generated_scenarios_include_only_real_changes_with_separate_assumptions(process_id):
    process = load_process(process_id)
    recs = recommendations(process)
    scenario = build_recommended_scenario(process, recs)
    validate_scenario(process, scenario)
    originals = {step["step_id"]: step for step in process["steps"]}
    by_id = {rec["step_id"]: rec for rec in recs}
    if process_id == "P003":
        assert scenario["step_overrides"] == []
        report = compare_scenarios(process, scenario)
        assert report["as_is"] == report["to_be"]
    else:
        assert scenario["step_overrides"]
        assert any("processing_min" in override for override in scenario["step_overrides"])
        assert any("waiting_min" in override for override in scenario["step_overrides"])
    for override in scenario["step_overrides"]:
        step = originals[override["step_id"]]
        rec = by_id[override["step_id"]]
        assert override.keys() & {"processing_min", "waiting_min"}
        if "processing_min" in override:
            assert override["processing_min"] != step["processing_min"]
            assert override["processing_assumption"] != rec["arguments"]
        if "waiting_min" in override:
            assert override["waiting_min"] != step["waiting_min"]
            assert "Организационное допущение" in override["waiting_assumption"]
            assert override["waiting_assumption"] != rec["risks_and_limits"]


def test_equal_waiting_proposal_does_not_create_override():
    process = load_process("P003")
    recommendation = recommendations(process)[0]
    step = next(s for s in process["steps"] if s["step_id"] == recommendation["step_id"])
    recommendation["waiting_after_assumption_min"] = step["waiting_min"]
    assert build_recommended_scenario(process, [recommendation])["step_overrides"] == []


def test_human_review_cap_applies_to_automatic_proposals():
    process = load_process("P001")
    recommendation = next(r for r in recommendations(process) if r["step_id"] == "s2")
    recommendation["active_after_min"] = 8
    with pytest.raises(ValueError, match="human_review reduction exceeds 50%"):
        build_recommended_scenario(process, [recommendation])

    manual_scenario = json.loads((ROOT / "docs" / "scenario_P001_to_be.json").read_text(encoding="utf-8"))
    validate_scenario(process, manual_scenario)


def test_generated_scenario_rejects_automating_manual_only_step():
    process = load_process("P001")
    step = next(s for s in process["steps"] if s["automation_policy"] == "manual_only")
    recommendation = {
        "step_id": step["step_id"],
        "problem": "Долгое ожидание",
        "technology": "rules_api",
        "active_after_min": step["processing_min"],
        "waiting_after_assumption_min": 0,
    }
    with pytest.raises(ValueError, match="manual_only"):
        build_recommended_scenario(process, [recommendation])
