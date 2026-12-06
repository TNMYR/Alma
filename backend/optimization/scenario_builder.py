"""Build and validate To-Be scenarios from automatically generated recommendations."""

from collections.abc import Iterable, Mapping

from backend.expert_system.thresholds import HUMAN_REVIEW_MAX_REDUCTION
from backend.models import AutomationPolicy, Technology

from .scenario_validator import MANUAL_TECHNOLOGIES, validate_scenario


_ACTIVE_WORK_REMOVED = {
    Technology.RULES_API: "часть ручных проверок выполняется по формализованным правилам через интеграцию",
    Technology.RPA: "повторяющиеся операции ввода и переноса выполняет робот",
    Technology.TEMPLATE_AUTOMATION: "подготовка типовых документов или уведомлений выполняется по шаблону",
    Technology.CLASSIC_ML: "модель готовит предварительную оценку для сотрудника",
    Technology.OCR_LLM_HUMAN_REVIEW: "распознавание сокращает ручной перенос данных из документов",
    Technology.LLM_ASSISTANT: "ассистент готовит черновик, сокращая время ручной подготовки",
}


def build_recommended_scenario(process: Mapping, recommendations: Iterable[Mapping]) -> dict:
    """Apply explicit time assumptions and validate the generated scenario."""
    originals = {step["step_id"]: step for step in process["steps"]}
    overrides = []
    for recommendation in recommendations:
        step_id = recommendation["step_id"]
        if step_id not in originals:
            raise ValueError(f"Unknown step_id: {step_id}")
        step = originals[step_id]
        active_before = step["processing_min"]
        waiting_before = step["waiting_min"]
        active_after = recommendation["active_after_min"]
        waiting_after = recommendation["waiting_after_assumption_min"]
        active_changed = active_after != active_before
        waiting_changed = waiting_after is not None and waiting_after != waiting_before
        if not (active_changed or waiting_changed):
            continue

        technology = recommendation["technology"]
        rationale = (recommendation.get("arguments") or "").strip()
        if not rationale:
            rationale = "Изменение времени этапа по результатам анализа."
        problem = (recommendation.get("problem") or "").strip()
        if problem:
            rationale = f"{rationale} Основание: {problem}"
        override = {"step_id": step_id, "technology": technology, "rationale": rationale}
        control = recommendation.get("human_control")
        if control:
            override["human_control"] = control

        if active_changed:
            if (
                step["automation_policy"] == AutomationPolicy.HUMAN_REVIEW
                and technology not in MANUAL_TECHNOLOGIES
            ):
                minimum = active_before * (1 - HUMAN_REVIEW_MAX_REDUCTION)
                # The expert system rounds recommended minutes to four decimal places.
                if active_after < min(minimum, round(minimum, 4)):
                    raise ValueError(f"{step_id}: automatic human_review reduction exceeds "
                                     f"{HUMAN_REVIEW_MAX_REDUCTION:.0%}")
            mechanism = _ACTIVE_WORK_REMOVED.get(technology)
            if mechanism is None:
                raise ValueError(f"{step_id}: no active-time assumption for {technology}")
            assumption = (
                f"Расчётное допущение: {mechanism}. Активное время на заявку "
                f"оценивается в {active_after:g} мин при исходных {active_before:g} мин."
            )
            if control:
                assumption += f" В оценке сохраняется проверка сотрудником: {control}"
            override.update(processing_min=active_after, processing_assumption=assumption)

        if waiting_changed:
            override.update(
                waiting_min=waiting_after,
                waiting_assumption=(
                    f"Организационное допущение: изменить порядок постановки задач "
                    f"в очередь исполнителя «{step['role']}» и ограничить число "
                    f"одновременных согласований. Оценка ожидания на заявку "
                    f"{waiting_after:g} мин при исходных {waiting_before:g} мин."
                ),
            )

        overrides.append(override)

    scenario = {
        "scenario_id": f"auto-{process['process_id']}",
        "process_id": process["process_id"],
        "name": f"To-Be по рекомендациям - {process['name']}",
        "note": (
            "Допущения сгенерированы детерминированно. Проверьте перед применением."
            if overrides else "Рекомендации сохраняют исходное время этапов."
        ),
        "step_overrides": overrides,
    }
    validate_scenario(process, scenario)
    return scenario
