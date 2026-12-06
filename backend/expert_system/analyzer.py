from __future__ import annotations

import json
from typing import Any

from .analysis_report import build_report
from .feature_extractor import ProcessFeatures, extract
from .priority_analyzer import prioritize
from .problem_detector import SignalKind
from .recommendations import (
    RecommendationSet,
    build_recommendations,
    recommendations_to_dict,
)
from .thresholds import HUMAN_REVIEW_MAX_REDUCTION, all_thresholds

VERDICT_NO_PROBLEMS = "no_significant_problems"
VERDICT_IMPROVEMENTS = "improvements_proposed"

NO_CHANGE_NOTE = (
    "Сознательно не предлагаем изменять процесс: экономический эффект ниже "
    "порогов окупаемости."
)

MANUAL_ONLY_NOTE = (
    "Сознательно не предлагаем изменять процесс: политика manual_only "
    "запрещает автоматизацию исполнения."
)

RECOMMENDATION_LIMITATIONS = (
    "Экономия активного времени рассчитана по коэффициентам "
    "ALLOW_RESIDUAL_SHARE / HUMAN_REVIEW_REDUCTION (см. thresholds) и является "
    "гипотезой, а не результатом моделирования.",
    "Ожидание после внедрения — отдельная организационная гипотеза "
    "(сокращение очереди вдвое на узких этапах); автоматизация его не даёт.",
    "Процесс считается линейным: ветвления, циклы и параллельные потоки "
    "не моделируются.",
)

def _effect_dict(
    process: ProcessFeatures, recs: RecommendationSet
) -> dict[str, Any]:
    active_after = round(process.active_minutes - recs.active_saved_min, 4)
    cycle_after = round(
        active_after + process.waiting_minutes - recs.org_waiting_saved_min, 4
    )
    return {
        "active_minutes_before": round(process.active_minutes, 4),
        "active_minutes_after": active_after,
        "active_saved_min": recs.active_saved_min,
        "active_reduction_percent": round(
            recs.active_saved_min / process.active_minutes * 100.0, 4
        )
        if process.active_minutes > 0
        else 0.0,
        "monthly_labor_hours_saved": round(
            process.monthly_labor_hours
            * recs.active_saved_min
            / process.active_minutes,
            4,
        )
        if process.active_minutes > 0
        else 0.0,
        "monthly_labor_saving_rub": round(
            process.monthly_labor_cost_rub
            * recs.active_saved_min
            / process.active_minutes,
            2,
        )
        if process.active_minutes > 0
        else 0.0,
        "organizational_waiting_saved_min": recs.org_waiting_saved_min,
        "cycle_minutes_after_assumption": cycle_after,
        "is_gross": True,
        "note": (
            "Эффект валовый: стоимость внедрения, лицензий, обучения "
            "и сопровождения не вычиталась; "
            + (
                "ожидание сокращено только организационной гипотезой."
                if recs.org_waiting_saved_min > 0
                else "ожидание не менялось — автоматизация его не сокращает."
            )
        ),
    }

def _verdict(
    process: ProcessFeatures,
    has_problems: bool,
    recs: RecommendationSet,
    problem_summary: str,
    significant_risks: bool,
) -> dict[str, str]:
    if not has_problems:
        return {
            "kind": VERDICT_NO_PROBLEMS,
            "title": "Существенных проблем нет — оптимизировать не требуется",
            "summary": (
                "Процесс прошёл проверку по раскрытым порогам: ни один этап не "
                "является узким местом по ожиданию, трудоёмкости или ошибкам. "
                "Не предлагаем изменять процесс ради изменения."
            ),
        }
    org_waiting_note = (
        f" Заодно возможна организационная гипотеза по ожиданию "
        f"({recs.org_waiting_saved_min:g} мин/заявку) — это не работа автоматизации."
        if recs.org_waiting_saved_min > 0
        else ""
    )
    if not recs.has_actual_changes and not significant_risks:
        manual_only = any(
            r.technology == "manual" and r.priority > 0
            for r in recs.recommendations
        )
        reason = MANUAL_ONLY_NOTE if manual_only else NO_CHANGE_NOTE
        return {
            "kind": VERDICT_NO_PROBLEMS,
            "title": "Проблемы есть, но менять процесс нецелесообразно",
            "summary": (
                f"Формальные сигналы есть ({problem_summary}), но предлагать "
                f"изменение нецелесообразно: {reason}{org_waiting_note}"
            ),
        }
    if significant_risks and not recs.has_actual_changes:
        title = "Нужна проверка рисков/качества — автоматизация здесь не окупается"
    else:
        title = "Найдены проблемные этапы — есть обоснованные улучшения"
    summary = f"Главные проблемы: {problem_summary}."
    if significant_risks:
        summary += (
            " На этапах с риском качества или согласования требуется проверка "
            "и контроль — даже если автоматизация времени не экономит."
        )
    else:
        summary += (
            " Предложены технологии с обязательной проверкой человека там, где "
            "этого требует политика; гипотетическая экономия — в разделе effect "
            "(валовая)."
        )
    summary += org_waiting_note
    return {"kind": VERDICT_IMPROVEMENTS, "title": title, "summary": summary}

def analyze(process: dict[str, Any]) -> dict[str, Any]:
    features = extract(process)
    analysis = build_report(features)
    priority = prioritize(features)
    recommendations = build_recommendations(features, priority.problems)

    top = priority.problems[:3]
    problem_summary = "; ".join(
        f"{p.step.step_id} ({p.problem.significance_label()})" for p in top
    ) or "—"
    significant_risks = any(
        SignalKind.QUALITY in item.problem.signals for item in priority.problems
    )
    verdict = _verdict(
        features,
        analysis.problem_report.has_problems(),
        recommendations,
        problem_summary,
        significant_risks,
    )

    return {
        "process": {
            "process_id": features.process_id,
            "name": features.name,
            "monthly_volume": features.monthly_volume,
            "hourly_cost_rub": features.hourly_cost_rub,
            "is_balanced": features.is_balanced,
            "balanced_reason": features.balanced_reason,
        },
        "verdict": verdict,
        "kpis_as_is": {
            "active_minutes": round(features.active_minutes, 4),
            "waiting_minutes": round(features.waiting_minutes, 4),
            "cycle_minutes": round(features.cycle_minutes, 4),
            "monthly_labor_hours": round(features.monthly_labor_hours, 4),
            "monthly_labor_cost_rub": round(features.monthly_labor_cost_rub, 2),
        },
        "steps": [
            {
                "step_id": s.step_id,
                "name": s.name,
                "role": s.role,
                "action_type": s.action_type,
                "automation_policy": s.automation_policy,
                "processing_min": s.processing_min,
                "waiting_min": s.waiting_min,
                "error_rate": s.error_rate,
                "share_active": round(s.share_active, 6),
                "share_waiting": round(s.share_waiting, 6),
                "share_cycle": round(s.share_cycle, 6),
                "signals": {
                    "waiting_bottleneck": s.is_waiting_bottleneck,
                    "active_bottleneck": s.is_active_bottleneck,
                    "high_error": s.is_high_error,
                },
                "potential_rub": round(s.potential_rub, 2),
            }
            for s in features.steps
        ],
        "problems": priority.to_dict(),
        "recommendations": recommendations_to_dict(recommendations),
        "effect": _effect_dict(features, recommendations),
        "thresholds": all_thresholds(),
        "limitations": list(analysis.limitations) + list(RECOMMENDATION_LIMITATIONS),
        "methodology": {
            "deterministic": True,
            "llm_used": False,
            "error_rate_in_kpi": False,
            "waiting_reduced_by_automation": False,
            "human_review_cap": HUMAN_REVIEW_MAX_REDUCTION,
        },
    }

def analyze_json(process_json: str) -> dict[str, Any]:
    return analyze(json.loads(process_json))
