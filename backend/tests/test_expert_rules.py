"""Экспертные свойства анализа: вердикт, политики, обоснованность решений."""

from __future__ import annotations

import pytest

from backend.expert_system import analyze
from backend.tests.conftest import load_process

MANUAL_TECHS = {"manual", "none"}


def test_p003_may_reject_optimisation(expected):
    result = analyze(load_process("P003"))
    assert result["verdict"]["kind"] == "no_significant_problems"
    assert result["effect"]["monthly_labor_saving_rub"] == 0.0
    assert result["recommendations"]["summary"]["active_saved_min"] == 0.0
    # «Не оптимизировать любой ценой»: этапы перечислены, но каждая
    # рекомендация — none/manual, а не автоматизация ради автоматизации.
    recs = result["recommendations"]["recommendations"]
    assert recs
    assert {r["technology"] for r in recs} == {"none", "manual"}
    # Отказ — обоснованный, а не «нечего сказать».
    assert "не" in result["verdict"]["summary"].lower()


def test_p001_and_p002_have_improvements():
    for process_id in ("P001", "P002"):
        result = analyze(load_process(process_id))
        assert result["verdict"]["kind"] == "improvements_proposed"
        assert result["effect"]["monthly_labor_saving_rub"] > 0


@pytest.mark.parametrize("process_id", ["P001", "P002", "P003"])
def test_every_recommendation_is_fully_justified(process_id):
    required = {
        "problem",
        "evidence",
        "technology",
        "arguments",
        "risks_and_limits",
    }
    result = analyze(load_process(process_id))
    for rec in result["recommendations"]["recommendations"]:
        assert required <= rec.keys()
        for field in required:
            assert isinstance(rec[field], str) and rec[field].strip()


@pytest.mark.parametrize("process_id", ["P001", "P002"])
def test_manual_only_steps_never_get_automation(process_id):
    data = load_process(process_id)
    policies = {s["step_id"]: s["automation_policy"] for s in data["steps"]}
    for rec in analyze(data)["recommendations"]["recommendations"]:
        if policies[rec["step_id"]] == "manual_only":
            assert rec["technology"] in MANUAL_TECHS


@pytest.mark.parametrize("process_id", ["P001", "P002"])
def test_human_review_steps_keep_human_control_and_cap(process_id):
    data = load_process(process_id)
    policies = {s["step_id"]: s["automation_policy"] for s in data["steps"]}
    for rec in analyze(data)["recommendations"]["recommendations"]:
        if policies[rec["step_id"]] != "human_review":
            continue
        if rec["technology"] in MANUAL_TECHS:
            continue
        text = rec["arguments"] + rec["risks_and_limits"]
        assert "human_control" in text
        assert "50%" in text


def test_thresholds_are_disclosed():
    data = analyze(load_process("P001"))
    assert data["thresholds"]
    assert len(data["thresholds"]) >= 20
    assert data["limitations"]


def test_analysis_is_deterministic_and_pure():
    data = load_process("P002")
    snapshot = repr(data)
    first = analyze(data)
    second = analyze(data)
    assert first == second
    assert repr(data) == snapshot
