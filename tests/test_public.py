"""Публичные приёмочные тесты (TESTS_PUBLIC.md) через HTTP API.

Запуск из корня репозитория:  pytest tests -v
Нужны: pip install pytest httpx   (jsonschema — по желанию, для проверки схем)
"""
from __future__ import annotations

import copy
import json

import pytest

TOL = 0.01
API = "/api/process"
METRIC_KEYS = ["active_minutes", "waiting_minutes", "cycle_minutes",
               "monthly_labor_hours", "monthly_labor_cost_rub"]


# ---------- вспомогательное ----------

def post(client, path, body):
    return client.post(f"{API}{path}", json=body)


def compare(client, process, scenario):
    return post(client, "/compare", {"process": process, "to_be": scenario})


def ok_compare(client, process, scenario) -> dict:
    r = compare(client, process, scenario)
    assert r.status_code == 200, r.text
    return r.json()


def assert_metrics(actual: dict, expected: dict, keys=METRIC_KEYS):
    for k in keys:
        assert actual[k] == pytest.approx(expected[k], abs=TOL), k


def override(scenario, step_id) -> dict:
    return next(o for o in scenario["step_overrides"] if o["step_id"] == step_id)


def only(scenario, *overrides):
    """Сценарий с заданными overrides вместо исходных."""
    s = copy.deepcopy(scenario)
    s["step_overrides"] = list(overrides)
    return s


def assert_rejected(client, process, scenario):
    r = compare(client, process, scenario)
    assert r.status_code == 422, f"ожидали 422, получили {r.status_code}: {r.text}"


# ---------- P01, P06, P07: импорт и валидация ----------

def test_P01_load_p001(client, p001):
    r = post(client, "/validate", p001)
    assert r.status_code == 200 and r.json() == {"ok": True, "errors": []}
    assert len(p001["steps"]) == 6
    assert sum(len(s["next_steps"]) for s in p001["steps"]) == 5


def test_P06_negative_processing_min(client, p001):
    p001["steps"][0]["processing_min"] = -1
    body = post(client, "/validate", p001).json()
    assert body["ok"] is False
    assert any("processing_min" in e for e in body["errors"])
    assert post(client, "/analyze", p001).status_code == 422


def test_P07_unknown_next_step(client, p001):
    p001["steps"][0]["next_steps"] = ["nope"]
    body = post(client, "/validate", p001).json()
    assert body["ok"] is False
    assert any("nope" in e for e in body["errors"])
    assert post(client, "/analyze", p001).status_code == 422


def test_duplicate_step_id_rejected(client, p001):
    p001["steps"][1]["step_id"] = p001["steps"][0]["step_id"]
    assert post(client, "/validate", p001).json()["ok"] is False


def test_non_linear_graph_rejected(client, p001):
    p001["steps"][0]["next_steps"] = ["s3"]  # перескок через s2
    assert post(client, "/validate", p001).json()["ok"] is False


def test_unknown_field_rejected(client, p001):
    p001["steps"][0]["surprise"] = 1
    assert post(client, "/validate", p001).json()["ok"] is False


def test_invalid_enum_rejected(client, p001):
    p001["steps"][0]["automation_policy"] = "sometimes"
    assert post(client, "/validate", p001).json()["ok"] is False


# ---------- P02, P08: KPI As-Is ----------

def test_P02_asis_p001(client, p001, expected):
    kpi = post(client, "/analyze", p001).json()["kpis_as_is"]
    assert_metrics(kpi, expected["P001_as_is"])


def test_P08_asis_p002(client, p002, expected):
    kpi = post(client, "/analyze", p002).json()["kpis_as_is"]
    assert_metrics(kpi, expected["P002_as_is"])


def test_asis_p003(client, p003, expected):
    kpi = post(client, "/analyze", p003).json()["kpis_as_is"]
    assert_metrics(kpi, expected["P003_as_is"])


def test_error_rate_not_in_kpi(client, p001):
    base = post(client, "/analyze", p001).json()["kpis_as_is"]
    for s in p001["steps"]:
        s["error_rate"] = 0.5
    assert post(client, "/analyze", p001).json()["kpis_as_is"] == base


def test_analyze_is_deterministic(client, p001):
    assert post(client, "/analyze", p001).json() == post(client, "/analyze", p001).json()


# ---------- P03: применение сценария ----------

def test_P03_apply_public_scenario(client, p001, scenario, expected):
    data = ok_compare(client, p001, scenario)
    assert_metrics(data["as_is"], expected["P001_as_is"])
    assert_metrics(data["to_be"], expected["P001_to_be"])
    d = data["delta"]
    for k, v in expected["P001_delta"].items():
        assert d[k] == pytest.approx(v, abs=TOL), k
    ids = {s["step_id"] for s in p001["steps"]}
    assert {s["step_id"] for s in data["steps"]} <= ids


# ---------- P04, P05: сценарный контекст ----------

def test_P04_volume_doubles_both_states(client, p001, scenario):
    base = ok_compare(client, p001, scenario)
    scenario["comparison_context"] = {"monthly_volume": 2000}
    big = ok_compare(client, p001, scenario)
    for state in ("as_is", "to_be"):
        assert big[state]["monthly_labor_hours"] == pytest.approx(2 * base[state]["monthly_labor_hours"], abs=TOL)
        assert big[state]["monthly_labor_cost_rub"] == pytest.approx(2 * base[state]["monthly_labor_cost_rub"], abs=TOL)
        for k in ("active_minutes", "waiting_minutes", "cycle_minutes"):
            assert big[state][k] == pytest.approx(base[state][k])
    assert big["comparison_context"]["monthly_volume"] == 2000
    # вернуть исходный контекст
    scenario.pop("comparison_context")
    assert ok_compare(client, p001, scenario)["as_is"] == base["as_is"]


def test_P05_rate_scales_cost_only(client, p001, scenario):
    base = ok_compare(client, p001, scenario)
    scenario["comparison_context"] = {"hourly_cost_rub": 1500}
    hi = ok_compare(client, p001, scenario)
    for state in ("as_is", "to_be"):
        assert hi[state]["monthly_labor_cost_rub"] == pytest.approx(1.25 * base[state]["monthly_labor_cost_rub"], abs=TOL)
        assert hi[state]["monthly_labor_hours"] == pytest.approx(base[state]["monthly_labor_hours"], abs=TOL)
        assert hi[state]["cycle_minutes"] == pytest.approx(base[state]["cycle_minutes"])


# ---------- P09: нельзя выдумывать проблемы ----------

def test_P09_optimized_process_has_no_improvements(client, p003):
    data = post(client, "/analyze", p003).json()
    assert data["verdict"]["kind"] == "no_significant_problems"
    assert data["problems"]["count"] == 0
    for r in data["recommendations"]["recommendations"]:
        assert r["technology"] in ("none", "manual")
        assert r["active_after_min"] == r["active_before_min"]


def test_P09_generated_to_be_saves_nothing(client, p003):
    to_be = post(client, "/to_be", p003)
    assert to_be.status_code == 200, to_be.text
    data = ok_compare(client, p003, to_be.json())
    assert data["delta"]["active_saved_per_case_min"] == pytest.approx(0, abs=TOL)


# ---------- P10: manual_only ----------

def test_P10_recommendations_respect_manual_only(client, p001):
    manual = {s["step_id"] for s in p001["steps"] if s["automation_policy"] == "manual_only"}
    assert manual, "в P001 должны быть manual_only этапы"
    for r in post(client, "/analyze", p001).json()["recommendations"]["recommendations"]:
        if r["step_id"] in manual:
            assert r["technology"] in ("manual", "none")
            assert r["active_after_min"] == r["active_before_min"]


def test_P10_scenario_cannot_automate_manual_only(client, p001, scenario):
    s = copy.deepcopy(scenario)
    override(s, "s4")["technology"] = "rpa"
    assert_rejected(client, p001, s)


def test_P10_scenario_cannot_cut_manual_only_active_time(client, p001, scenario):
    s = copy.deepcopy(scenario)
    o = override(s, "s4")
    o["processing_min"] = 5
    o["processing_assumption"] = "проверка: сокращение ручного времени"
    assert_rejected(client, p001, s)


def test_P10_manual_only_waiting_change_needs_assumption_only(client, p001, scenario):
    # в публичном сценарии s5: ожидание 120 -> 110 с waiting_assumption — допустимо
    assert ok_compare(client, p001, scenario)["to_be"]["waiting_minutes"] == pytest.approx(206)


# ---------- P11, P12: прямое значение или множитель ----------

def test_P11_value_and_factor_together_rejected(client, p001, scenario):
    for field in ("processing", "waiting"):
        s = only(scenario, {
            "step_id": "s2", "technology": "ocr_llm_human_review", "rationale": "тест",
            "human_control": "Специалист проверяет результат",
            f"{field}_min": 5, f"{field}_factor": 0.5, f"{field}_assumption": "тест",
        })
        assert_rejected(client, p001, s)


def test_P12_factor_applies_to_original_and_is_idempotent(client, p001, scenario):
    s = only(scenario, {
        "step_id": "s2", "technology": "ocr_llm_human_review", "rationale": "тест",
        "human_control": "Специалист проверяет результат",
        "processing_factor": 0.5, "processing_assumption": "тест",
    })
    first = ok_compare(client, p001, s)
    second = ok_compare(client, p001, s)
    expected_active = 68 - 18 + 9
    assert first["to_be"]["active_minutes"] == pytest.approx(expected_active)
    assert second["to_be"]["active_minutes"] == pytest.approx(expected_active)
    assert first["to_be"]["waiting_minutes"] == pytest.approx(245)  # ожидание не тронуто


def test_negative_factor_rejected(client, p001, scenario):
    s = only(scenario, {
        "step_id": "s1", "technology": "rules_api", "rationale": "тест",
        "processing_factor": -0.1, "processing_assumption": "тест",
    })
    assert_rejected(client, p001, s)


# ---------- P13: логика сценария ----------

def test_P13_unknown_step_id(client, p001, scenario):
    s = copy.deepcopy(scenario)
    s["step_overrides"].append({"step_id": "zzz", "technology": "none", "rationale": "тест"})
    assert_rejected(client, p001, s)


def test_P13_duplicate_step_id(client, p001, scenario):
    s = copy.deepcopy(scenario)
    s["step_overrides"].append(copy.deepcopy(override(s, "s1")))
    assert_rejected(client, p001, s)


def test_P13_foreign_process_id(client, p001, scenario):
    scenario["process_id"] = "P999"
    assert_rejected(client, p001, scenario)


# ---------- P14, P15: контроль человека и допущения ----------

def test_P14_human_review_needs_human_control(client, p001, scenario):
    s = copy.deepcopy(scenario)
    override(s, "s2").pop("human_control")
    assert_rejected(client, p001, s)


def test_P15_waiting_change_needs_assumption(client, p001, scenario):
    s = copy.deepcopy(scenario)
    override(s, "s1").pop("waiting_assumption")
    assert_rejected(client, p001, s)


def test_processing_change_needs_assumption(client, p001, scenario):
    s = copy.deepcopy(scenario)
    override(s, "s1").pop("processing_assumption")
    assert_rejected(client, p001, s)


def test_generated_to_be_is_self_consistent(client, p001):
    r = post(client, "/to_be", p001)
    assert r.status_code == 200, r.text
    to_be = r.json()
    assert to_be["process_id"] == p001["process_id"]
    for o in to_be["step_overrides"]:
        if "processing_min" in o:
            assert o.get("processing_assumption")
        if "waiting_min" in o:
            assert o.get("waiting_assumption")
    s2 = next(o for o in to_be["step_overrides"] if o["step_id"] == "s2")
    assert s2.get("human_control"), "human_review этап без human_control"
    # сгенерированный сценарий должен приниматься калькулятором
    data = ok_compare(client, p001, to_be)
    assert data["delta"]["active_saved_per_case_min"] >= 0


# ---------- P16: неизменность As-Is ----------

def test_P16_asis_is_not_mutated(p001, scenario):
    from backend.optimization.effect_estimator import estimate_effect

    process_before, scenario_before = copy.deepcopy(p001), copy.deepcopy(scenario)
    estimate_effect(as_is=p001, scenario=scenario)
    assert p001 == process_before
    assert scenario == scenario_before


def test_P16_analyze_does_not_change_repeat_results(client, p001, scenario):
    first = ok_compare(client, p001, scenario)
    ok_compare(client, p001, only(scenario))  # пустой сценарий между вызовами
    assert ok_compare(client, p001, scenario) == first


def test_empty_scenario_means_no_change(client, p001, scenario):
    data = ok_compare(client, p001, only(scenario))
    assert data["to_be"] == data["as_is"]
    assert data["delta"]["gross_labor_saving_rub_per_month"] == pytest.approx(0, abs=TOL)


# ---------- схемы (если установлен jsonschema) ----------

def test_example_files_match_schemas(schema_path, p001, p002, p003, scenario):
    jsonschema = pytest.importorskip("jsonschema")
    proc_schema = json.loads(schema_path("process.schema.json", "process_schema.json").read_text(encoding="utf-8"))
    for p in (p001, p002, p003):
        jsonschema.validate(p, proc_schema)
    to_be_schema = json.loads(schema_path("to_be.schema.json", "to_be_schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(scenario, to_be_schema)


def test_generated_to_be_matches_schema(client, schema_path, p001):
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(schema_path("to_be.schema.json", "to_be_schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(post(client, "/to_be", p001).json(), schema)
