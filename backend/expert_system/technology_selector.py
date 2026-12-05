"""Подбор технологии для этапа по его типу действия и политике автоматизации.

Здесь решается только «чем технически можно помочь этапу». Значимость
проблемы учитывается отдельно в recommendations.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .thresholds import HUMAN_REVIEW_MAX_REDUCTION, MIN_MONTHLY_SAVING_RUB

MANUAL = "manual"
NONE = "none"

_TECH_BY_ACTION = {
    "rule_check": "rules_api",
    "data_lookup": "rules_api",
    "data_entry": "rpa",
    "document_analysis": "ocr_llm_human_review",
    "reporting": "llm_assistant",
    "notification": "template_automation",
    "expert_judgment": "classic_ml",
    "other": "rules_api",
}

_HUMAN_REVIEW_SUPPORT = frozenset({"rpa", "template_automation", "rules_api"})
_SUPPORT_TECHS = frozenset({"classic_ml", "ocr_llm_human_review", "llm_assistant"})


@dataclass(frozen=True)
class StepTechnology:
    """Результат подбора технологии для этапа."""

    technology: Optional[str]
    human_control: Optional[str]
    human_review_required: bool
    processing_factor: Optional[float]  # доля сохранённого активного времени вне поддержки
    reason: str


def flatten_technology(action_type: str, policy: str) -> str:
    """Технология этапа по матрице и политике, без учёта значимости проблемы."""
    base = _TECH_BY_ACTION.get(action_type, "other") if action_type else "other"
    base = _TECH_BY_ACTION.get(base, base)
    if policy == "manual_only":
        return MANUAL
    if policy == "human_review":
        return base if base in _HUMAN_REVIEW_SUPPORT else "ocr_llm_human_review"
    return base


def _default_human_control(step) -> str:
    return (
        f"Роль «{step.role}» проверяет и подтверждает результат технологии "
        "до передачи на следующий этап; финальное решение принимает человек, "
        "не алгоритм."
    )


def select_technology(step, problem_exists: bool) -> StepTechnology:
    """Подобрать технологию с учётом политики.

    problem_exists=False и малый потенциал у allow-этапа -> NONE.
    """
    policy = getattr(step, "automation_policy", "allow")
    potential_rub = getattr(step, "potential_rub", 0.0)

    if policy == "allow" and not problem_exists and potential_rub < MIN_MONTHLY_SAVING_RUB:
        return StepTechnology(
            technology=NONE,
            human_control=None,
            human_review_required=False,
            processing_factor=None,
            reason=(
                f"Этап не отнесён к проблемным, а экономический потенциал ≈ "
                f"{potential_rub:.0f} ₽/мес ниже порога {MIN_MONTHLY_SAVING_RUB:.0f} ₽/мес — "
                "внедрение технологии не окупится"
            ),
        )

    if policy == "manual_only":
        return StepTechnology(
            technology=MANUAL,
            human_control=None,
            human_review_required=False,
            processing_factor=None,
            reason=(
                "automation_policy=manual_only: выполнение этапа остаётся за человеком, "
                "автоматизация не применяется. Активное время не сокращается технологией."
            ),
        )

    base_tech = getattr(step, "action_type", "")
    tech = _TECH_BY_ACTION.get(base_tech, "other") if base_tech else "other"
    tech = _TECH_BY_ACTION.get(tech, tech)

    if policy == "human_review":
        if tech in _SUPPORT_TECHS:
            return StepTechnology(
                technology=tech,
                human_control=_default_human_control(step),
                human_review_required=True,
                processing_factor=None,
                reason=(
                    f"automation_policy=human_review: технология «{tech}» работает только "
                    "как поддержка с человеческой проверкой; сокращение активного времени "
                    f"не более {HUMAN_REVIEW_MAX_REDUCTION * 100:.0f}% от As-Is."
                ),
            )
        support = "ocr_llm_human_review"
        return StepTechnology(
            technology=support,
            human_control=_default_human_control(step),
            human_review_required=True,
            processing_factor=None,
            reason=(
                f"automation_policy=human_review: технология «{support}» работает только "
                "как поддержка с человеческой проверкой; сокращение активного времени "
                f"не более {HUMAN_REVIEW_MAX_REDUCTION * 100:.0f}% от As-Is."
            ),
        )

    return StepTechnology(
        technology=tech,
        human_control=None,
        human_review_required=False,
        processing_factor=None,
        reason=(
            f"automation_policy=allow: автоматизация разрешена; выбрана по типу действия "
            f"«{base_tech}»."
        ),
    )
