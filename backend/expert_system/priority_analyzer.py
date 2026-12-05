"""Приоритет проблем в масштабе процесса и флаг «не оптимизировать любой ценой».

priority = score * (0.5 + 0.5 * доля_этапа_в_цикле / максимальная_доля).
discouraged = проблема по трудоёмкости, но потенциал ниже порога окупаемости.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .feature_extractor import ProcessFeatures, StepMetrics
from .problem_detector import (
    Problem,
    ProblemReport,
    SignalKind,
    detect,
)
from .thresholds import MIN_MONTHLY_SAVING_RUB, SCORE_HIGH, SCORE_MEDIUM


@dataclass(frozen=True)
class PrioritizedProblem:
    """Проблема с приоритетом этапа в процессе."""

    problem: Problem
    step: StepMetrics
    priority: float
    discouraged: bool
    reason: str


@dataclass(frozen=True)
class PriorityReport:
    """Итог: проблемы по приоритету + сводка."""

    problems: list[PrioritizedProblem]
    problem_report: ProblemReport
    process: ProcessFeatures

    @property
    def top(self) -> Optional[PrioritizedProblem]:
        return self.problems[0] if self.problems else None

    def to_dict(self) -> dict:
        return {
            "problems": [
                {
                    "step_id": p.problem.step_id,
                    "step_name": p.step.name,
                    "priority": round(p.priority, 2),
                    "significance": significance_label(p.problem.score),
                    "discouraged": p.discouraged,
                    "reason": p.reason,
                    "problem": p.problem.problem,
                    "evidence": "; ".join(e.text for e in p.problem.evidence),
                    "score": p.problem.score,
                    "signals": [s.value for s in p.problem.signals],
                }
                for p in self.problems
            ],
            "total_score": self.problem_report.total_score(),
            "count": len(self.problems),
        }


def _share_boost(step: StepMetrics, max_share: float) -> float:
    if max_share <= 0:
        return 1.0
    return 0.5 + 0.5 * (step.share_cycle / max_share)


def prioritize(process: ProcessFeatures) -> PriorityReport:
    """Сопоставить проблемы с приоритетом этапов."""
    problem_report = detect(process)
    by_step = {s.step_id: s for s in process.steps}
    max_share = max((s.share_cycle for s in process.steps), default=0.0)

    problems: list[PrioritizedProblem] = []
    for problem in problem_report.problems:
        step = by_step.get(problem.step_id)
        if step is None:
            continue

        priority = problem.score * _share_boost(step, max_share)

        has_waiting = SignalKind.WAITING in problem.signals
        # Трудоёмкость, долю цикла и потенциал упрощения считаем работой над
        # активным временем; качество и ожидание сами по себе — нет.
        has_active = any(
            s in (SignalKind.ACTIVE, SignalKind.SHARE, SignalKind.SIMPLE_POTENTIAL)
            for s in problem.signals
        )

        # «Не оптимизировать любой ценой»: решается только по трудоёмкости.
        discouraged = False
        reason = ""
        if has_active and step.potential_rub < MIN_MONTHLY_SAVING_RUB:
            discouraged = True
            reason = (
                f"экономический потенциал этапа ≈ {step.potential_rub:.0f} ₽/мес "
                f"ниже порога {MIN_MONTHLY_SAVING_RUB:.0f} ₽/мес — автоматизация не окупится"
            )
        elif has_waiting and not has_active:
            reason = (
                "проблема в ожидании: решается только организационно "
                "(очередь, параллельное согласование), автоматизация активной работы неприменима"
            )
        elif not has_active and SignalKind.QUALITY in problem.signals:
            reason = "проблема связана только с качеством (ошибки), снижается контролем"

        problems.append(
            PrioritizedProblem(
                problem=problem,
                step=step,
                priority=priority,
                discouraged=discouraged,
                reason=reason,
            )
        )

    problems.sort(key=lambda p: p.priority, reverse=True)
    return PriorityReport(problems=problems, problem_report=problem_report, process=process)


def significance_label(score: float) -> str:
    """Человекочитаемая значимость по баллам."""
    if score >= SCORE_HIGH:
        return "высокая"
    if score >= SCORE_MEDIUM:
        return "средняя"
    return "низкая"
