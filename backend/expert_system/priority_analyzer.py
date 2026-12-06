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
from .thresholds import (
    ALLOW_RESIDUAL_SHARE,
    HUMAN_REVIEW_REDUCTION,
    MIN_MONTHLY_SAVING_RUB,
    SCORE_HIGH,
    SCORE_MEDIUM,
)

@dataclass(frozen=True)
class PrioritizedProblem:
    problem: Problem
    step: StepMetrics
    priority: float
    discouraged: bool
    reason: str

@dataclass(frozen=True)
class PriorityReport:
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

def _share_boost(step: StepMetrics, max_active: float, max_waiting: float) -> float:
    active = step.share_active / max_active if max_active > 0 else 0.0
    waiting = step.share_waiting / max_waiting if max_waiting > 0 else 0.0
    return 0.5 + 0.5 * max(active, waiting)

def expected_saving_rub(step: StepMetrics) -> float:
    """Ожидаемая экономия от автоматизации — та же база, что и в эффекте."""
    if step.automation_policy == "manual_only":
        return 0.0
    reduction = (
        HUMAN_REVIEW_REDUCTION
        if step.automation_policy == "human_review"
        else 1.0 - ALLOW_RESIDUAL_SHARE
    )
    saved_min = step.processing_min * reduction
    return saved_min / 60.0 * step.hourly_cost_rub * step.monthly_volume

def prioritize(process: ProcessFeatures) -> PriorityReport:
    problem_report = detect(process)
    by_step = {s.step_id: s for s in process.steps}
    max_active = max((s.share_active for s in process.steps), default=0.0)
    max_waiting = max((s.share_waiting for s in process.steps), default=0.0)

    problems: list[PrioritizedProblem] = []
    for problem in problem_report.problems:
        step = by_step.get(problem.step_id)
        if step is None:
            continue

        priority = problem.score * _share_boost(step, max_active, max_waiting)

        has_waiting = SignalKind.WAITING in problem.signals
        has_active = any(
            s in (SignalKind.ACTIVE, SignalKind.SHARE, SignalKind.SIMPLE_POTENTIAL)
            for s in problem.signals
        )
        has_quality = SignalKind.QUALITY in problem.signals

        expected_saving = expected_saving_rub(step)
        discouraged = (
            (has_active or has_waiting)
            and step.automation_policy != "manual_only"
            and expected_saving < MIN_MONTHLY_SAVING_RUB
        )
        reason = ""
        if step.automation_policy == "manual_only":
            reason = (
                "политика manual_only: активная работа неизменна, автоматизация "
                "исполнения не предлагается; эффект возможен только организационно"
            )
        elif discouraged:
            reason = (
                f"расчётная экономия от автоматизации ≈ {expected_saving:.0f} ₽/мес "
                f"ниже порога {MIN_MONTHLY_SAVING_RUB:.0f} ₽/мес — автоматизация не окупится"
            )
            if has_waiting and not has_active:
                reason += "; проблема сокращается только ожиданием"
        elif has_waiting and not has_active:
            if has_quality:
                reason = (
                    "проблема в ожидании и ошибках: автоматизация исполнения не "
                    "сокращает время; снижение — организационно и контролем качества"
                )
            else:
                reason = (
                    "проблема сокращается только ожиданием: автоматизация активного "
                    "времени не заявляется, возможна организационная гипотеза"
                )
        elif has_quality and not has_active:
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
    if score >= SCORE_HIGH:
        return "высокая"
    if score >= SCORE_MEDIUM:
        return "средняя"
    return "низкая"
