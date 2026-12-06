"""Тесты логики экспертной системы (без HTTP): признаки, проблемы, приоритеты,
выбор технологии, рекомендации и инварианты на случайных процессах.

Запуск из корня репозитория:  pytest tests -v
Тесты с пометкой xfail фиксируют найденные расхождения в логике: когда
исправите код, уберите пометку.
"""
from __future__ import annotations

import copy
import json
import random
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.expert_system import thresholds as T
from backend.expert_system.analyzer import analyze
from backend.expert_system.feature_extractor import extract
from backend.expert_system.priority_analyzer import prioritize
from backend.expert_system.problem_detector import SignalKind, detect
from backend.expert_system.technology_selector import (
    flatten_technology,
    select_technology,
)

ROOT = Path(__file__).resolve().parents[1]
SKIP = {"node_modules", ".venv", "venv", ".git", "__pycache__"}
ACTIONS = ["data_entry", "document_analysis", "rule_check", "data_lookup",
           "expert_judgment", "approval", "notification", "reporting", "other"]
POLICIES = ["allow", "human_review", "manual_only"]
LABOR_SIGNALS = {"active_bottleneck", "share_bottleneck", "simplification_potential"}


# ---------- данные и конструкторы ----------

def load(name: str) -> dict:
    import os
    bases = ([Path(os.environ["PUBLIC_DATA_DIR"])] if os.environ.get("PUBLIC_DATA_DIR") else []) + [ROOT]
    for base in bases:
        for p in base.rglob(name):
            if not SKIP & set(p.parts):
                return json.loads(p.read_text(encoding="utf-8"))
    pytest.skip(f"Не найден {name}; задайте PUBLIC_DATA_DIR")


def step(i, processing=1.0, waiting=1.0, action="data_entry", policy="allow",
         role="Оператор", error=None):
    return {"step_id": f"s{i}", "name": f"Этап {i}", "role": role, "action_type": action,
            "processing_min": processing, "waiting_min": waiting, "error_rate": error,
            "automation_policy": policy, "next_steps": []}


def proc(*steps, volume=1000, cost=1000.0):
    steps = list(steps)
    for a, b in zip(steps, steps[1:]):
        a["next_steps"] = [b["step_id"]]
    return {"process_id": "X", "name": "X", "monthly_volume": volume,
            "hourly_cost_rub": cost, "steps": steps}


def random_process(rng: random.Random) -> dict:
    n = rng.randint(1, 8)
    steps = [step(i + 1,
                  processing=round(rng.choice([0, 0.5, 2, 5, 10, 20, 45, 60]) * rng.random(), 2),
                  waiting=round(rng.choice([0, 1, 10, 40, 120, 480]) * rng.random(), 2),
                  action=rng.choice(ACTIONS), policy=rng.choice(POLICIES),
                  role=rng.choice(["Оператор", "Специалист", "Сервис"]),
                  error=rng.choice([None, 0.0, 0.03, 0.1, 0.2])) for i in range(n)]
    return proc(*steps, volume=rng.choice([1, 40, 300, 5000]), cost=rng.choice([0, 500, 1400, 3000]))


# ---------- признаки и KPI ----------

def test_kpis_match_reference_values():
    ref = {"P001.json": (68, 245, 313, 1133.3333, 1_360_000),
           "P002.json": (155, 525, 680, 103.3333, 144_666.6667),
           "P003.json": (2.9, 3.4, 6.3, 14.5, 15_950)}
    for name, (a, w, c, h, rub) in ref.items():
        f = extract(load(name))
        assert f.active_minutes == pytest.approx(a, abs=1e-6), name
        assert f.waiting_minutes == pytest.approx(w, abs=1e-6), name
        assert f.cycle_minutes == pytest.approx(c, abs=1e-6), name
        assert f.monthly_labor_hours == pytest.approx(h, abs=0.01), name
        assert f.monthly_labor_cost_rub == pytest.approx(rub, abs=0.01), name


def test_shares_sum_to_one():
    for name in ("P001.json", "P002.json", "P003.json"):
        f = extract(load(name))
        assert sum(s.share_active for s in f.steps) == pytest.approx(1.0, abs=1e-9)
        assert sum(s.share_cycle for s in f.steps) == pytest.approx(1.0, abs=1e-9)
        if f.waiting_minutes > 0:
            assert sum(s.share_waiting for s in f.steps) == pytest.approx(1.0, abs=1e-9)


def test_p001_bottlenecks():
    f = extract(load("P001.json"))
    assert {"s2", "s4", "s5"} <= set(f.bottleneck_step_ids)
    assert not {"s1", "s6"} & set(f.bottleneck_step_ids)
    assert not f.is_balanced


def test_p003_is_balanced():
    f = extract(load("P003.json"))
    assert f.bottleneck_step_ids == [] and f.is_balanced


def test_potential_formula_and_service_steps():
    f = extract(load("P001.json"))
    s2 = next(s for s in f.steps if s.step_id == "s2")
    assert s2.potential_rub == pytest.approx(18 * 0.3 * 1000 / 60 * 1200)  # 108 000
    svc = extract(proc(step(1, 30, 0, role="Сервис")))
    assert svc.steps[0].potential_rub == 0.0


def test_zero_processes_do_not_crash():
    f = extract(proc(step(1, 0, 0), step(2, 0, 0)))
    assert f.cycle_minutes == 0 and all(s.share_cycle == 0 for s in f.steps)
    analyze(proc(step(1, 0, 0), step(2, 0, 0)))


# ---------- детектор проблем ----------

def test_p001_problem_scores_and_order():
    rep = detect(extract(load("P001.json")))
    scores = {p.step_id: p.score for p in rep.problems}
    assert scores["s2"] == 8.0  # ожидание + трудоёмкость + ошибки
    assert {"s2", "s4", "s5"} <= set(scores) and not {"s1", "s6"} & set(scores)
    ordered = [p.score for p in rep.problems]
    assert ordered == sorted(ordered, reverse=True)


def test_p003_has_no_problems():
    assert not detect(extract(load("P003.json"))).has_problems()


def test_service_step_is_not_manual_labor_signal():
    rep = detect(extract(proc(step(1, 30, 0, role="Сервис"), step(2, 1, 1))))
    assert all(SignalKind.ACTIVE not in p.signals for p in rep.problems)


def test_quality_only_signal():
    rep = detect(extract(proc(step(1, 1, 1, error=0.1), step(2, 40, 40))))
    p1 = next(p for p in rep.problems if p.step_id == "s1")
    assert p1.signals == (SignalKind.QUALITY,) and p1.score == T.WEIGHT_HIGH_ERROR


@pytest.mark.xfail(reason="Сигнал трудоёмкости считается по доле цикла вместе с ожиданием: "
                          "этап с 1 мин работы и 100 мин ожидания помечается как трудоёмкий",
                   strict=False)
def test_waiting_dominated_step_is_not_labor_intensive():
    rep = detect(extract(proc(step(1, 1, 100), step(2, 1, 1))))
    p = next(p for p in rep.problems if p.step_id == "s1")
    assert SignalKind.ACTIVE not in p.signals


# ---------- приоритеты ----------

def test_p001_priorities():
    rep = prioritize(extract(load("P001.json")))
    prios = [p.priority for p in rep.problems]
    assert prios == sorted(prios, reverse=True)
    assert {"s2", "s4", "s5"} <= {p.problem.step_id for p in rep.problems}
    assert not any(p.discouraged for p in rep.problems)


def test_discouraged_depends_on_payback():
    cheap = prioritize(extract(proc(step(1, 20, 0), volume=1, cost=100)))
    rich = prioritize(extract(proc(step(1, 20, 0), volume=5000, cost=1500)))
    assert cheap.problems[0].discouraged is True
    assert rich.problems[0].discouraged is False


# ---------- выбор технологии ----------

def _s(policy, action, potential=0.0):
    return SimpleNamespace(automation_policy=policy, action_type=action,
                           potential_rub=potential, role="Роль")


def test_manual_only_never_automated():
    for action in ACTIONS:
        for problem in (True, False):
            t = select_technology(_s("manual_only", action), problem)
            assert t.technology == "manual" and not t.human_review_required


def test_human_review_always_has_human_control():
    for action in ACTIONS:
        t = select_technology(_s("human_review", action), True)
        assert t.technology not in (None, "none", "manual")
        assert t.human_review_required and t.human_control


def test_allow_without_problem_and_low_potential_is_none():
    t = select_technology(_s("allow", "rule_check", potential=100), False)
    assert t.technology == "none"


def test_allow_follows_action_matrix():
    expect = {"rule_check": "rules_api", "data_entry": "rpa",
              "notification": "template_automation", "reporting": "llm_assistant"}
    for action, tech in expect.items():
        assert select_technology(_s("allow", action), True).technology == tech


def test_flatten_respects_policy():
    for action in ACTIONS:
        assert flatten_technology(action, "manual_only") == "manual"
        assert flatten_technology(action, "human_review") != "manual"


@pytest.mark.xfail(reason="select_technology для human_review + rule_check выбирает LLM "
                          "(ocr_llm_human_review), хотя flatten_technology и текст рекомендаций "
                          "говорят, что для формальных правил достаточно rules_api",
                   strict=False)
def test_human_review_rule_check_does_not_need_llm():
    assert select_technology(_s("human_review", "rule_check"), True).technology == "rules_api"


# ---------- рекомендации на примерах ----------

def test_p001_recommendations():
    d = analyze(load("P001.json"))
    recs = {r["step_id"]: r for r in d["recommendations"]["recommendations"]}
    assert d["verdict"]["kind"] == "improvements_proposed"
    assert set(recs) == {f"s{i}" for i in range(1, 7)}
    s2 = recs["s2"]
    assert s2["technology"] == "ocr_llm_human_review" and s2["human_control"]
    assert s2["active_after_min"] == pytest.approx(10.8)
    assert s2["waiting_after_assumption_min"] == pytest.approx(20)
    for sid in ("s4", "s5"):  # manual_only
        assert recs[sid]["technology"] == "manual"
        assert recs[sid]["active_after_min"] == recs[sid]["active_before_min"]
    for sid in ("s1", "s6"):
        assert recs[sid]["technology"] == "none"
    e = d["effect"]
    assert e["active_saved_min"] >= 7.2  # минимум эффект от s2
    # деньги согласованы с минутами: 1000 заявок × 1200 ₽/ч / 60
    assert e["monthly_labor_saving_rub"] == pytest.approx(e["active_saved_min"] * 20_000, abs=0.01)
    assert e["organizational_waiting_saved_min"] == pytest.approx(110)


def test_p003_recommends_nothing():
    d = analyze(load("P003.json"))
    assert d["verdict"]["kind"] == "no_significant_problems"
    assert all(r["technology"] in ("none", "manual") for r in d["recommendations"]["recommendations"])
    assert d["effect"]["active_saved_min"] == 0


def test_error_rate_does_not_change_effect():
    base = analyze(load("P001.json"))
    p = load("P001.json")
    for s in p["steps"]:
        s["error_rate"] = 0.01
    changed = analyze(p)
    assert changed["kpis_as_is"] == base["kpis_as_is"]


def test_analyze_is_pure_and_deterministic():
    p = load("P001.json")
    snapshot = copy.deepcopy(p)
    first = analyze(p)
    assert p == snapshot
    assert analyze(p) == first


def test_waiting_only_step_gets_no_time_savings():
    """Одно ожидание технологией не лечится: минуты работы не сокращаются."""
    d = analyze(proc(step(1, 4, 100), step(2, 40, 1), step(3, 1, 1), volume=5000, cost=2000))
    r = next(r for r in d["recommendations"]["recommendations"] if r["step_id"] == "s1")
    assert r["active_saved_min"] == 0 and r["monthly_saving_rub"] == 0
    assert r["waiting_after_assumption_min"] == pytest.approx(50)


def test_p004_savings_only_from_labor_signals_and_discouraged_is_honest():
    d = analyze(load("P004.json"))
    signals = {p["step_id"]: set(p["signals"]) for p in d["problems"]["problems"]}
    potential = {s["step_id"]: s["potential_rub"] for s in d["steps"]}
    recs = d["recommendations"]["recommendations"]
    for r in recs:
        if r["active_saved_min"] > 0:
            assert LABOR_SIGNALS & signals.get(r["step_id"], set()), r["step_id"]
        if r["discouraged"]:  # «не окупится» допустимо только при потенциале ниже порога
            assert potential[r["step_id"]] < T.MIN_MONTHLY_SAVING_RUB, r["step_id"]
            assert r["monthly_saving_rub"] == 0, r["step_id"]
    assert d["effect"]["active_saved_min"] == pytest.approx(sum(r["active_saved_min"] for r in recs), abs=1e-3)


def test_waiting_note_has_no_bankers_rounding():
    d = analyze(load("P004.json"))
    for r in d["recommendations"]["recommendations"]:
        after = r["waiting_after_assumption_min"]
        if after is not None:
            assert f"до {after:g} мин/заявку" in r["arguments"], r["step_id"]


# ---------- инварианты на случайных процессах ----------

def test_invariants_on_random_processes():
    rng = random.Random(2026)
    for n in range(300):
        p = random_process(rng)
        ctx = f"случай #{n}: {json.dumps(p, ensure_ascii=False)}"
        d = analyze(p)
        by_step = {s["step_id"]: s for s in p["steps"]}
        recs = d["recommendations"]["recommendations"]
        signals_by_step = {x["step_id"]: set(x["signals"]) for x in d["problems"]["problems"]}

        assert sorted(r["step_id"] for r in recs) == sorted(by_step), ctx
        assert d["verdict"]["kind"] in ("improvements_proposed", "no_significant_problems"), ctx
        scores = [x["priority"] for x in d["problems"]["problems"]]
        assert scores == sorted(scores, reverse=True), ctx

        for r in recs:
            src = by_step[r["step_id"]]
            if src["automation_policy"] == "manual_only":
                assert r["technology"] in ("manual", "none"), ctx
                assert r["active_after_min"] == r["active_before_min"], ctx
            if src["automation_policy"] == "human_review" and r["technology"] not in ("manual", "none"):
                assert r["human_control"], ctx
                assert r["active_saved_min"] <= 0.5 * r["active_before_min"] + 1e-9, ctx
            assert 0 <= r["active_after_min"] <= r["active_before_min"] + 1e-9, ctx
            if r["waiting_after_assumption_min"] is not None:
                assert 0 <= r["waiting_after_assumption_min"] <= src["waiting_min"], ctx
                assert src["waiting_min"] >= T.WAITING_BOTTLENECK_MIN, ctx
            if r["technology"] == "none":
                assert r["active_saved_min"] == 0, ctx
            if r["active_saved_min"] > 0:  # экономия времени только за счёт трудоёмкости
                assert LABOR_SIGNALS & signals_by_step.get(r["step_id"], set()), ctx

        saved = sum(r["active_saved_min"] for r in recs)
        assert d["effect"]["active_saved_min"] == pytest.approx(saved, abs=1e-3), ctx
        assert d["effect"]["active_minutes_after"] >= -1e-9, ctx
        if not d["problems"]["problems"]:
            assert d["verdict"]["kind"] == "no_significant_problems", ctx


def test_service_step_gets_no_labor_savings():
    d = analyze(proc(step(1, 20, 100, role="Сервис"), step(2, 1, 1)))
    r = next(r for r in d["recommendations"]["recommendations"] if r["step_id"] == "s1")
    assert r["active_saved_min"] == 0


# ---------- пороги ----------

def test_threshold_consistency():
    assert T.SCORE_HIGH > T.SCORE_MEDIUM > 0
    assert 0 < T.HUMAN_REVIEW_REDUCTION <= T.HUMAN_REVIEW_MAX_REDUCTION < 1
    assert 0 < T.ALLOW_RESIDUAL_SHARE < 1
    assert T.MINOR_SHARE_THRESHOLD < T.SHARE_BOTTLENECK_THRESHOLD


def test_all_constants_are_disclosed():
    """Методика раскрывает все пороги и веса (требование кейса)."""
    disclosed = set(T.all_thresholds())
    names = {k.lower() for k, v in vars(T).items() if k.isupper() and isinstance(v, (int, float))}
    assert names - disclosed == set(), f"не раскрыты: {sorted(names - disclosed)}"
