"""Отчёт As-Is: KPI, проблемы, значимость. Слой «что не так».

Итоговый вердикт строится в analyzer.py, так как зависит от рекомендаций.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .feature_extractor import ProcessFeatures, extract
from .problem_detector import EvidenceItem, Problem, ProblemReport, detect
from .thresholds import all_thresholds

VERDICT_CAVEAT = (
    "Не оптимизировать любой ценой: автоматизация оправдана только при "
    "подтверждённых проблемах и выгоде больше стоимости внедрения "
    "и сопровождения."
)

ANALYSIS_LIMITATIONS = (
    "Модель линейная: каждая операция выполняется один раз, ветвления, "
    "циклы и параллельность не учитываются.",
    "error_rate — диагностический признак; он не превращается в дополнительное "
    "рабочее время и не входит в KPI.",
    "Потенциал экономии — гипотеза (валовая экономия труда), без стоимости "
    "внедрения, лицензий и сопровождения.",
    "Ожидание сокращается только организационными допущениями, а не "
    "автоматизацией.",
)


@dataclass(frozen=True)
class AnalysisReport:
    """Отчёт анализа As-Is (слой «что не так»)."""

    process: ProcessFeatures
    problem_report: ProblemReport
    verdict_kind: str
    verdict_title: str
    verdict_summary: str
    caveat: str = VERDICT_CAVEAT
    limitations: tuple[str, ...] = ANALYSIS_LIMITATIONS
    thresholds: dict[str, float] = field(default_factory=all_thresholds)

    @property
    def problems(self) -> list[Problem]:
        return self.problem_report.problems

    @property
    def total_potential_rub(self) -> float:
        return self.process.total_potential_rub

    @property
    def problems_by_step(self) -> dict[str, Problem]:
        return self.problem_report.by_step()


def _evidence_dict(items: list[EvidenceItem]) -> list[dict[str, str]]:
    return [{"code": item.code, "text": item.text} for item in items]


def build_report(process: ProcessFeatures) -> AnalysisReport:
    problem_report = detect(process)
    caveat = VERDICT_CAVEAT
    has_problems = problem_report.has_problems()
    return AnalysisReport(
        process=process,
        problem_report=problem_report,
        verdict_kind="improvements_proposed" if has_problems else "no_significant_problems",
        verdict_title="Анализ проблем As-Is",
        verdict_summary=(
            f"Найдено проблем: {len(problem_report.problems)}; итоговый балл "
            f"значимости {problem_report.total_score():g}. {caveat}"
        ),
        caveat=caveat,
    )


def analyze_process(process: dict[str, Any]) -> dict[str, Any]:
    """Анализ As-Is без рекомендаций: {report: ..., ...} в JSON-форме."""
    features = extract(process)
    report = build_report(features)
    return {
        "process": {
            "process_id": features.process_id,
            "name": features.name,
            "is_balanced": features.is_balanced,
        },
        "kpis_as_is": _kpi_dict(features),
        "problems": [
            {
                "step_id": p.step_id,
                "title": _problem_title(p),
                "problem": p.problem,
                "evidence": _evidence_dict(p.evidence),
                "score": p.score,
                "significance": p.significance(),
                "signals": list(p.signals),
            }
            for p in report.problems
        ],
        "considered_not_changed": [
            _not_changed(s.step_id, s.name, s.potential_rub)
            for s in features.steps
            if s.step_id not in {p.step_id for p in report.problems}
        ],
        "total_potential_rub": round(features.total_potential_rub, 2),
        "verdict_kind": report.verdict_kind,
        "verdict_title": report.verdict_title,
        "verdict_summary": report.verdict_summary,
        "caveat": report.caveat,
        "limitations": list(report.limitations),
        "thresholds": report.thresholds,
    }


def _problem_title(problem: Problem) -> str:
    """Короткий заголовок по главному сигналу проблемы."""
    if "waiting_bottleneck" in problem.signals:
        return "Длительное ожидание"
    if "active_bottleneck" in problem.signals or "simplification_potential" in problem.signals:
        return "Высокая ручная трудоёмкость"
    if "quality_errors" in problem.signals:
        return "Частые ошибки"
    return "Проблемный этап"


def _not_changed(step_id: str, name: str, potential_rub: float) -> dict[str, Any]:
    return {
        "step_id": step_id,
        "name": name,
        "reason": "Не выявлено проблемных сигналов по раскрытым порогам.",
        "potential_rub": round(potential_rub, 2),
    }


def _kpi_dict(process: ProcessFeatures) -> dict[str, float]:
    return {
        "active_minutes": round(process.active_minutes, 4),
        "waiting_minutes": round(process.waiting_minutes, 4),
        "cycle_minutes": round(process.cycle_minutes, 4),
        "monthly_labor_hours": round(process.monthly_labor_hours, 4),
        "monthly_labor_cost_rub": round(process.monthly_labor_cost_rub, 2),
    }
