"""KPI As-Is по формулам CALCULATION_RULES.md и публичные метрики Alma."""

from __future__ import annotations

import pytest

from backend.expert_system import analyze
from backend.tests.conftest import load_process


def _close(actual: float, expected_value: float, digits: int = 3) -> bool:
    return round(actual, digits) == round(expected_value, digits)


@pytest.mark.parametrize("process_id", ["P001", "P002", "P003"])
def test_kpis_as_is_match_public_metrics(process_id, expected):
    result = analyze(load_process(process_id))
    kpi = result["kpis_as_is"]
    ref = expected[f"{process_id}_as_is"]
    assert _close(kpi["active_minutes"], ref["active_minutes"])
    assert _close(kpi["waiting_minutes"], ref["waiting_minutes"])
    assert _close(kpi["cycle_minutes"], ref["cycle_minutes"])
    assert _close(kpi["monthly_labor_hours"], ref["monthly_labor_hours"])
    assert _close(kpi["monthly_labor_cost_rub"], ref["monthly_labor_cost_rub"], 2)


def test_p001_analytics_are_model_independent():
    result = analyze(load_process("P001"))
    assert result["kpis_as_is"]["cycle_minutes"] == 313
    assert result["effect"]["is_gross"] is True


def test_monthly_volume_and_rate_scale_money_only():
    base = load_process("P001")
    doubled = dict(base, monthly_volume=base["monthly_volume"] * 2)
    pricier = dict(base, hourly_cost_rub=base["hourly_cost_rub"] * 1.25)

    kpi = analyze(base)["kpis_as_is"]
    kpi2 = analyze(doubled)["kpis_as_is"]
    kpi3 = analyze(pricier)["kpis_as_is"]

    assert kpi2["monthly_labor_hours"] == pytest.approx(kpi["monthly_labor_hours"] * 2)
    assert kpi2["monthly_labor_cost_rub"] == pytest.approx(
        kpi["monthly_labor_cost_rub"] * 2
    )
    assert kpi2["cycle_minutes"] == kpi["cycle_minutes"]
    assert kpi3["monthly_labor_cost_rub"] == pytest.approx(
        kpi["monthly_labor_cost_rub"] * 1.25
    )
    assert kpi3["cycle_minutes"] == kpi["cycle_minutes"]


def test_error_rate_never_enters_kpi():
    base = load_process("P001")
    noisy = {
        **base,
        "steps": [
            {**s, "error_rate": 0.9 if s.get("error_rate") is not None else None}
            for s in base["steps"]
        ],
    }
    assert analyze(noisy)["kpis_as_is"] == analyze(base)["kpis_as_is"]
    assert analyze(base)["methodology"]["error_rate_in_kpi"] is False


def test_methodology_flags():
    m = analyze(load_process("P001"))["methodology"]
    assert m["deterministic"] is True
    assert m["llm_used"] is False
    assert m["waiting_reduced_by_automation"] is False
    assert m["human_review_cap"] == 0.5


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
