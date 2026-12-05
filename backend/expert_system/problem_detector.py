"""Выявление проблем по признакам этапа и их значимость в баллах.

Пороги и веса — в thresholds.py. Ошибки (error_rate) — только диагностика.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .feature_extractor import ProcessFeatures, StepMetrics
from .thresholds import (
    ACTIVE_BOTTLENECK_MIN,
    FAST_STEP_MIN,
    HIGH_ERROR_RATE,
    SCORE_HIGH,
    SCORE_MEDIUM,
    SHARE_BOTTLENECK_THRESHOLD,
    WEIGHT_ACTIVE_BOTTLENECK,
    WEIGHT_DOMINANT_WAITING,
    WEIGHT_HIGH_ERROR,
    WEIGHT_SHARE_BOTTLENECK,
    WEIGHT_SIMPLE_POTENTIAL,
    WEIGHT_WAITING_BOTTLENECK,
)

SIGNAL_WAITING = "waiting_bottleneck"
SIGNAL_ACTIVE = "active_bottleneck"
SIGNAL_SHARE = "share_bottleneck"
SIGNAL_QUALITY = "quality_errors"
SIGNAL_SIMPLE_POTENTIAL = "simplification_potential"


class SignalKind(str, Enum):
    """Виды сигналов проблемы; значения соответствуют контракту to_be."""

    WAITING = SIGNAL_WAITING
    ACTIVE = SIGNAL_ACTIVE
    SHARE = SIGNAL_SHARE
    QUALITY = SIGNAL_QUALITY
    SIMPLE_POTENTIAL = SIGNAL_SIMPLE_POTENTIAL


_WEIGHTS = {
    SIGNAL_WAITING: WEIGHT_WAITING_BOTTLENECK,
    SIGNAL_ACTIVE: WEIGHT_ACTIVE_BOTTLENECK,
    SIGNAL_SHARE: WEIGHT_SHARE_BOTTLENECK,
    SIGNAL_QUALITY: WEIGHT_HIGH_ERROR,
    SIGNAL_SIMPLE_POTENTIAL: WEIGHT_SIMPLE_POTENTIAL,
}

_TITLES = {
    SIGNAL_WAITING: "Длительное ожидание",
    SIGNAL_ACTIVE: "Высокая ручная трудоёмкость",
    SIGNAL_SHARE: "Большая доля в цикле",
    SIGNAL_SIMPLE_POTENTIAL: "Потенциал упрощения",
    SIGNAL_QUALITY: "Частые ошибки",
}

_SIGNIFICANCE = {"high": "высокая", "medium": "средняя", "low": "низкая"}


@dataclass(frozen=True)
class EvidenceItem:
    """Отдельный факт-основание проблемы (без формулировок)."""

    code: str
    text: str


@dataclass(frozen=True)
class Problem:
    """Одна выявленная проблема с доказательствами и значимостью."""

    step_id: str
    title: str
    problem: str
    evidence: list[EvidenceItem]
    score: float
    signals: tuple[SignalKind, ...]

    def significance(self) -> str:
        if self.score >= SCORE_HIGH:
            return "high"
        if self.score >= SCORE_MEDIUM:
            return "medium"
        return "low"

    def significance_label(self) -> str:
        return _SIGNIFICANCE.get(self.significance(), self.significance())


@dataclass(frozen=True)
class ProblemReport:
    """Итог детектора: отсортированные по значимости проблемы."""

    problems: list[Problem] = field(default_factory=list)

    def total_score(self) -> float:
        return sum(p.score for p in self.problems)

    def by_step(self) -> dict[str, Problem]:
        return {p.step_id: p for p in self.problems}

    def has_problems(self) -> bool:
        return bool(self.problems)


def _signals_for_step(step: StepMetrics) -> list[SignalKind]:
    signals: list[SignalKind] = []
    if step.is_waiting_bottleneck:
        signals.append(SignalKind.WAITING)
    # Автоматика («Сервис») — не ручная трудоёмкость.
    if step.is_active_bottleneck and not step.is_service:
        signals.append(SignalKind.ACTIVE)
    if step.is_high_error:
        signals.append(SignalKind.QUALITY)
    # Нет явного сигнала, но этап занимает значимую долю цикла — потенциал
    # упрощения, пригодный для организационного вмешательства.
    if (
        not signals
        and not step.is_service
        and step.share_cycle >= SHARE_BOTTLENECK_THRESHOLD
        and step.processing_min >= FAST_STEP_MIN
    ):
        signals.append(SignalKind.SIMPLE_POTENTIAL)
    return signals


def _describe(step: StepMetrics, signals: list[SignalKind]) -> str:
    parts: list[str] = []
    if SIGNAL_WAITING in signals:
        parts.append(
            f"высокое ожидание {step.waiting_min:g} мин/заявку "
            f"({step.share_waiting * 100:.1f}% всего ожидания)"
        )
    if SIGNAL_ACTIVE in signals:
        if step.processing_min >= ACTIVE_BOTTLENECK_MIN:
            reason = f"≥ {ACTIVE_BOTTLENECK_MIN:g} мин"
        else:
            reason = f"доля в цикле {step.share_cycle * 100:.1f}%"
        parts.append(
            f"высокая трудоёмкость {step.processing_min:g} мин/заявку ({reason})"
        )
    if SIGNAL_QUALITY in signals:
        parts.append(
            f"высокая доля ошибок error_rate={step.error_rate:g} "
            f"(порог {HIGH_ERROR_RATE:g})"
        )
    if SIGNAL_SIMPLE_POTENTIAL in signals:
        parts.append(
            f"значимая доля цикла {step.share_cycle * 100:.1f}% "
            "без критических значений — потенциал упрощения"
        )
    text = "; ".join(parts)
    return text[0].upper() + text[1:]


def _evidence(step: StepMetrics) -> list[EvidenceItem]:
    error = "не задан" if step.error_rate is None else f"{step.error_rate:g}"
    parts = [
        ("step_type", f"action_type={step.action_type}; automation_policy={step.automation_policy}"),
        (
            "active_time",
            f"активное время {step.processing_min:g} мин/заявку "
            f"({step.share_active * 100:.1f}% активной работы процесса)",
        ),
        (
            "waiting_time",
            f"ожидание {step.waiting_min:g} мин/заявку "
            f"({step.share_waiting * 100:.1f}% ожидания процесса)",
        ),
        ("cycle_share", f"доля в цикле {step.share_cycle * 100:.1f}%"),
        ("error_rate", f"error_rate={error}"),
        (
            "potential",
            f"потенциал этапа ≈ {step.potential_rub:.0f} ₽/мес "
            "(при сокращении активного времени на 30%)",
        ),
    ]
    return [EvidenceItem(code=code, text=text) for code, text in parts]


def detect(process: ProcessFeatures) -> ProblemReport:
    """Найти проблемы по этапам и отсортировать их по значимости."""
    dominant_waiting = None
    waiting_steps = [s for s in process.steps if s.is_waiting_bottleneck]
    if waiting_steps:
        dominant_waiting = max(waiting_steps, key=lambda s: s.waiting_min)

    problems: list[Problem] = []
    for step in process.steps:
        signals = _signals_for_step(step)
        if not signals:
            continue
        score = sum(_WEIGHTS[s] for s in signals)
        # Самый долгий ожидающий этап весит больше: это главный источник цикла.
        if (
            dominant_waiting is not None
            and dominant_waiting.step_id == step.step_id
            and step.is_waiting_bottleneck
        ):
            score += WEIGHT_DOMINANT_WAITING
        problems.append(
            Problem(
                step_id=step.step_id,
                title=_TITLES[signals[0]],
                problem=_describe(step, signals),
                evidence=_evidence(step),
                score=round(score, 2),
                signals=tuple(signals),
            )
        )
    problems.sort(key=lambda p: p.score, reverse=True)
    return ProblemReport(problems=problems)
