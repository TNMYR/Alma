from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .feature_extractor import ProcessFeatures, StepMetrics
from .priority_analyzer import PrioritizedProblem, expected_saving_rub
from .problem_detector import SignalKind
from .technology_selector import (
    _HUMAN_REVIEW_SUPPORT,
    _SUPPORT_TECHS,
    _TECH_BY_ACTION,
    MANUAL,
    NONE,
    StepTechnology,
    flatten_technology,
    select_technology,
)
from .thresholds import (
    ALLOW_RESIDUAL_SHARE,
    HUMAN_REVIEW_MAX_REDUCTION,
    HUMAN_REVIEW_REDUCTION,
    MIN_CASE_SAVING_MIN,
    MIN_MONTHLY_SAVING_RUB,
)

_HUMAN_CONTROL_TECHS = _SUPPORT_TECHS

_TECH_ARGUMENTS: dict[str, str] = {
    "rules_api": (
        "Правило сверки формализуемо: API/модуль правил даёт то же решение, "
        "что и специалист, но без ручного перебора. GenAI здесь избыточен и "
        "дороже по сопровождению, чем детерминированные правила."
    ),
    "rpa": (
        "Перенос данных из известных систем кнопка-в-кнопку повторяем: "
        "RPA воспроизводит сценарий пользователя без изменения учётных систем."
    ),
    "ocr_llm_human_review": (
        "Распознавание документов уменьшает ручное извлечение данных; решение "
        "по содержимому остаётся за сотрудником, который проверяет результат."
    ),
    "llm_assistant": (
        "Подготовка текста — генеративная задача: ассистент собирает черновик "
        "по данным, сотрудник правит и утверждает. Финальный текст всегда "
        "проверяет человек."
    ),
    "template_automation": (
        "Уведомления по шаблону не требуют интеллекта: подстановка полей в "
        "готовый шаблон дешевле и стабильнее любой модели."
    ),
    "classic_ml": (
        "Экспертная оценка опирается на исторические паттерны: классическая "
        "модель ранжирует риски как подсказку, решение принимает специалист."
    ),
    "manual": (
        "Политика manual_only запрещает автоматизацию исполнения: этап "
        "остаётся ручным, технология не подменяет человека."
    ),
    "none": (
        "Этап не отнесён к проблеме и даёт меньший потенциал экономии, чем "
        "стоит внедрение и сопровождение."
    ),
}

_TECH_RISKS: dict[str, str] = {
    "rules_api": (
        "Риск: правила не покрывают исключения — нужен журнал отказов и "
        "ручной разбор. Ограничение: качество зависит от полноты формализации."
    ),
    "rpa": (
        "Риск: хрупкость сценария при изменении интерфейсов систем. "
        "Ограничение: уменьшает только ручной ввод, не устраняет необходимость "
        "проверки данных."
    ),
    "ocr_llm_human_review": (
        "Риск: ошибки распознавания (искажение реквизитов), галлюцинации "
        "модели на нестандартных документах. Ограничение: без проверки человека "
        "использовать результат нельзя."
    ),
    "llm_assistant": (
        "Риск: неточный или стилистически неверный черновик, утечка данных в "
        "промптах. Ограничение: сотрудник тратит время на редактирование, "
        "экономия зависит от качества черновика."
    ),
    "template_automation": (
        "Риск: неверный адресат/шаблон при сложных маршрутах согласования. "
        "Ограничение: не сокращает само ожидание решения."
    ),
    "classic_ml": (
        "Риск: модель ошибается на редких кейсах и смещает оценку к среднему; "
        "нужен мониторинг качества. Ограничение: решение и ответственность "
        "остаются за экспертом."
    ),
    "manual": (
        "Ограничение: время и нагрузка этапа не меняются, ожидание сокращается "
        "только организационно."
    ),
    "none": (
        "Ограничение: проблему не устраняем сознательно — экономический эффект "
        "ниже стоимости внедрения."
    ),
}

@dataclass(frozen=True)
class Recommendation:
    step_id: str
    step_name: str
    problem: str
    evidence: str
    technology: str
    arguments: str
    risks_and_limits: str
    human_control: Optional[str]
    active_before_min: float
    active_after_min: float
    active_saved_min: float
    monthly_saving_rub: float
    monthly_saving_hours: float
    waiting_after_assumption_min: Optional[float]
    priority: float
    discouraged: bool

@dataclass(frozen=True)
class RecommendationSet:
    process_id: str
    recommendations: list[Recommendation]
    active_saved_min: float
    monthly_saving_rub: float
    monthly_saving_hours: float
    org_waiting_saved_min: float
    has_actual_changes: bool

    def by_step(self) -> dict[str, Recommendation]:
        return {r.step_id: r for r in self.recommendations}

    @property
    def total_active_after(self) -> float:
        return sum(r.active_after_min for r in self.recommendations)

_SIGNAL_LABELS: dict[str, str] = {
    SignalKind.WAITING.value: "высокое ожидание",
    SignalKind.ACTIVE.value: "высокая ручная трудоёмкость",
    SignalKind.SHARE.value: "большая доля в цикле",
    SignalKind.SIMPLE_POTENTIAL.value: "потенциал упрощения",
    SignalKind.QUALITY.value: "качество/ошибки",
}

# Экономию активного времени можно заявлять только при сигнале трудоёмкости.
_ACTIVE_SIGNALS = frozenset(
    {SignalKind.ACTIVE, SignalKind.SHARE, SignalKind.SIMPLE_POTENTIAL}
)

def _monthly_saving(step: StepMetrics, saved_min: float) -> float:
    return saved_min / 60.0 * step.hourly_cost_rub * step.monthly_volume

def _active_after(step: StepMetrics, tech: StepTechnology) -> float:
    if tech.human_review_required:
        reduction = min(HUMAN_REVIEW_REDUCTION, HUMAN_REVIEW_MAX_REDUCTION)
        return round(step.processing_min * (1.0 - reduction), 4)
    if tech.technology in _HUMAN_CONTROL_TECHS and tech.human_control:
        return round(step.processing_min * (1.0 - HUMAN_REVIEW_REDUCTION), 4)
    if tech.technology in (MANUAL, NONE) or not tech.technology:
        return step.processing_min
    return round(step.processing_min * ALLOW_RESIDUAL_SHARE, 4)

_SIGNIFICANCE_LABELS = {"high": "высокая", "medium": "средняя", "low": "низкая"}

def _arguments(p: PrioritizedProblem, tech: StepTechnology) -> str:
    step = p.step
    labels = ", ".join(_SIGNAL_LABELS.get(s.value, s.value) for s in p.problem.signals)
    significance = _SIGNIFICANCE_LABELS.get(
        p.problem.significance(), p.problem.significance()
    )
    parts = [
        f"Сигналы: {labels} (значимость {significance}).",
        _TECH_ARGUMENTS.get(tech.technology or NONE) or tech.reason,
    ]
    if tech.human_review_required:
        parts.append(
            "Политика human_review соблюдена: технология — только черновая "
            f"поддержка, сокращение активного времени ≤ "
            f"{HUMAN_REVIEW_MAX_REDUCTION * 100:.0f}%."
        )
    if tech.technology == MANUAL:
        parts.append(
            "Политика manual_only соблюдена: автоматизация не предлагается, "
            "активное время не сокращается."
        )
    if tech.technology in _HUMAN_CONTROL_TECHS:
        parts.append(
            "Результат технологии обязательно проверяет человек — это условие "
            "применимости, а не пожелание."
        )
    if SignalKind.QUALITY in p.problem.signals:
        parts.append(
            f"Частота ошибок {step.error_rate:g} — диагностический признак: "
            "технология снижает ошибки, но в KPI они не добавляются."
        )
    if step.is_waiting_bottleneck:
        parts.append(
            "Сокращение ожидания автоматизацией не утверждается — оно "
            "предлагается лишь отдельной организационной гипотезой."
        )
    return " ".join(parts)

def _risks_for_step(
    step: StepMetrics, tech: StepTechnology, discouraged: bool = False
) -> str:
    base = _TECH_RISKS.get(tech.technology or NONE, "")
    parts = [base]
    if tech.human_review_required:
        parts.append(
            "Внедрение возможно только для поддержки с обязательным "
            f"human_control; сокращение активного времени ограничено "
            f"{HUMAN_REVIEW_REDUCTION * 100:.0f}% при лимите ≤"
            f"{HUMAN_REVIEW_MAX_REDUCTION * 100:.0f}%."
        )
    if discouraged:
        parts.append(
            f"Расчётная экономия от автоматизации ниже порога "
            f"{MIN_MONTHLY_SAVING_RUB:.0f} ₽/мес — эффект может не покрыть "
            "стоимость внедрения и сопровождения."
        )
    parts.append(
        "Все цифры эффекта — валовые: стоимость лицензий, разработки, обучения "
        "и сопровождения не вычиталась."
    )
    return " ".join(x for x in parts if x)

def _risks(p: PrioritizedProblem, tech: StepTechnology) -> str:
    step = p.step
    text = _risks_for_step(step, tech, discouraged=p.discouraged)
    if tech.technology in _HUMAN_CONTROL_TECHS and SignalKind.QUALITY in p.problem.signals:
        text += (
            " Ошибки распознавания/модели могут сохраняться на редких кейсах — "
            "нужна выборка для контроля качества."
        )
    if p.discouraged and tech.technology != NONE:
        text += (
            f" Расчётная экономия от автоматизации ({expected_saving_rub(step):.0f} ₽/мес) "
            f"ниже порога {MIN_MONTHLY_SAVING_RUB:.0f} ₽/мес — даже выбранный "
            "вариант может не окупиться без исключения ручных операций и "
            "упрощения."
        )
    return text

_ORGANIZATIONAL_HINT: dict[str, str] = {
    "approval": "лимита одновременных согласований",
    "expert_judgment": "лимита одновременных экспертных сессий",
    "data_entry": "сокращения ручных передач между исполнителями",
    "data_lookup": "доступа к данным без повторных запросов",
    "rule_check": "единой очереди проверок",
    "document_analysis": "приоритизации входящих документов",
    "reporting": "регламента подготовки отчётов",
    "notification": "настройки очереди отправки уведомлений",
    "other": "сокращения простоев в очереди",
}

def _organizational_note(p: PrioritizedProblem) -> str:
    step = p.step
    hint = _ORGANIZATIONAL_HINT.get(
        step.action_type, "сокращения простоев в очереди"
    )
    return (
        "Организационное допущение (не автоматизация): сократить ожидание "
        f"этапа с {step.waiting_min:g} до {step.waiting_min * 0.5:g} "
        f"мин/заявку за счёт потока задач у исполнителя роли «{step.role}» и "
        f"{hint}. В KPI активного времени это не входит."
    )

def _implemented_tech_by_action(action_type: str, policy: str) -> str:
    return flatten_technology(action_type, policy)

def _tech_arguments(step: StepMetrics) -> str:
    if step.automation_policy == "manual_only":
        return (
            "Уже выбран человек, а не автоматизация: политика manual_only "
            "запрещает автоматизацию исполнения. Активное время не меняется — "
            "вмешательство принесло бы только расходы."
        )
    if step.is_service:
        return (
            "Этап исполняет сервис, а не сотрудник: повторная автоматизация не "
            "имеет смысла, время процесса завязано на работу системы."
        )
    implemented = flatten_technology(step.action_type, step.automation_policy)
    base = _TECH_BY_ACTION.get(step.action_type, "rules_api")
    if step.automation_policy == "human_review" and base in _HUMAN_REVIEW_SUPPORT:
        state = (
            f"Политика human_review уже означает, что ручная работа выполнена "
            f"поддержкой «{implemented}» с проверкой человека;"
        )
    else:
        state = (
            f"Политика allow разрешает автоматизацию; не исключено, что этап "
            f"уже выполняется с «{implemented}»;"
        )
    case_saved = step.processing_min * (1.0 - ALLOW_RESIDUAL_SHARE)
    if (
        step.potential_rub < MIN_MONTHLY_SAVING_RUB
        or case_saved < MIN_CASE_SAVING_MIN
    ):
        tail = (
            "сам этап не является узким местом, а дальнейшее вмешательство "
            "не окупается — выигрыш меньше порогов MIN_MONTHLY_SAVING_RUB и "
            "MIN_CASE_SAVING_MIN."
        )
    else:
        tail = (
            "сам этап не является узким местом, поэтому в приоритет не попал, "
            f"хотя потенциал здесь ≈ {step.potential_rub:.0f} ₽/мес — "
            "вмешательство требует отдельного обоснования."
        )
    return f"{state} {tail}"

def _quality_recommendation(p: PrioritizedProblem) -> Recommendation:
    step = p.step
    tech = select_technology(step, problem_exists=True)
    return Recommendation(
        step_id=step.step_id,
        step_name=step.name,
        problem=p.problem.problem,
        evidence="; ".join(e.text for e in p.problem.evidence),
        technology=tech.technology or NONE,
        arguments=(
            "Проблема диагностическая: высокая частота ошибок. "
            + (_TECH_ARGUMENTS.get(tech.technology or NONE) or tech.reason)
            + " error_rate в KPI не входит; экономические минуты от качества "
            "не заявляются, поэтому потенциал данного этапа — контроль "
            "качества, а не экономия времени."
        ),
        risks_and_limits=(
            _risks(p, tech)
            + " Снижение ошибок требует регламента проверки; цифровой эффект "
            "в ₽ по этому этапу не гарантируется."
        ),
        human_control=tech.human_control,
        active_before_min=step.processing_min,
        active_after_min=step.processing_min,
        active_saved_min=0.0,
        monthly_saving_rub=0.0,
        monthly_saving_hours=0.0,
        waiting_after_assumption_min=None,
        priority=round(p.priority, 2),
        discouraged=False,
    )

def _no_change_problem(step: StepMetrics) -> str:
    if step.is_service:
        return (
            "Проблема не выявлена: этап выполняет сервис, автоматизировать "
            "нечего — изменение к приоритету не относится."
        )
    return "Проблема не выявлена — этап к приоритету не относится."

def _no_change_discouraged(step: StepMetrics) -> bool:
    if step.is_service:
        return False
    if step.automation_policy == "manual_only":
        return False
    return step.potential_rub < MIN_MONTHLY_SAVING_RUB

def _no_change_risks(step: StepMetrics, discouraged: bool) -> str:
    headline = _no_change_problem(step).split(":")[0].split(" — ")[0].lower()
    parts = [f"Ограничение: {headline}."]
    if step.is_service:
        parts.append("Сервис уже выполняет работу — автоматизировать нечего.")
    if step.automation_policy == "manual_only":
        parts.append("Вмешательство дало бы только расходы без эффекта.")
    if discouraged:
        parts.append(
            f"Экономический потенциал этапа ниже порога "
            f"{MIN_MONTHLY_SAVING_RUB:.0f} ₽/мес — эффект может не покрыть "
            "стоимость внедрения и сопровождения."
        )
    parts.append(
        "Все цифры эффекта — валовые: стоимость лицензий, разработки, обучения "
        "и сопровождения не вычиталась."
    )
    return " ".join(parts)

def _no_change_recommendation(step: StepMetrics) -> Recommendation:
    er = step.error_rate if step.error_rate is not None else "—"
    discouraged = _no_change_discouraged(step)
    technology = MANUAL if step.automation_policy == "manual_only" else NONE
    return Recommendation(
        step_id=step.step_id,
        step_name=step.name,
        problem=_no_change_problem(step),
        evidence=(
            f"активное время {step.processing_min:g} мин/заявку, ожидание "
            f"{step.waiting_min:g} мин, доля в цикле {step.share_cycle * 100:.1f}%, "
            f"error_rate={er}, потенциал ≈ {step.potential_rub:.0f} ₽/мес "
            f"(порог {MIN_MONTHLY_SAVING_RUB:.0f} ₽/мес)"
        ),
        technology=technology,
        arguments=_tech_arguments(step),
        risks_and_limits=_no_change_risks(step, discouraged),
        human_control=None,
        active_before_min=step.processing_min,
        active_after_min=step.processing_min,
        active_saved_min=0.0,
        monthly_saving_rub=0.0,
        monthly_saving_hours=0.0,
        waiting_after_assumption_min=None,
        priority=0.0,
        discouraged=discouraged,
    )

def build_recommendations(
    process: ProcessFeatures, prioritized: list[PrioritizedProblem]
) -> RecommendationSet:
    problem_steps = {p.problem.step_id for p in prioritized}
    result: list[Recommendation] = []

    for item in prioritized:
        if not any(
            s in (
                SignalKind.WAITING,
                SignalKind.ACTIVE,
                SignalKind.SHARE,
                SignalKind.SIMPLE_POTENTIAL,
            )
            for s in item.problem.signals
        ):
            result.append(_quality_recommendation(item))
            continue

        step = item.step
        tech = select_technology(step, problem_exists=True)
        claims_active_saving = (
            any(s in _ACTIVE_SIGNALS for s in item.problem.signals)
            and not item.discouraged
        )
        if claims_active_saving:
            active_after = _active_after(step, tech)
            active_saved = round(step.processing_min - active_after, 4)
            saving_rub = _monthly_saving(step, active_saved)
            saving_hours = active_saved * step.monthly_volume / 60.0
        else:
            active_after = step.processing_min
            active_saved = 0.0
            saving_rub = 0.0
            saving_hours = 0.0
        waiting_after = None
        if step.is_waiting_bottleneck:
            waiting_after = round(step.waiting_min * 0.5, 4)

        arguments = _arguments(item, tech)
        if not claims_active_saving:
            arguments += (
                " Сокращение активного времени по этапу не заявляется: нет "
                "сигнала трудоёмкости или этап исключён из экономии."
            )
        risks = _risks(item, tech)
        if waiting_after is not None:
            arguments += " " + _organizational_note(item)
            risks += (
                " Сокращение ожидания вдвое — управленческая гипотеза: зависит "
                "от загрузки исполнителей и может не подтвердиться."
            )

        result.append(
            Recommendation(
                step_id=step.step_id,
                step_name=step.name,
                problem=item.problem.problem,
                evidence="; ".join(e.text for e in item.problem.evidence),
                technology=tech.technology or NONE,
                arguments=arguments,
                risks_and_limits=risks,
                human_control=tech.human_control,
                active_before_min=step.processing_min,
                active_after_min=active_after,
                active_saved_min=active_saved,
                monthly_saving_rub=round(saving_rub, 2),
                monthly_saving_hours=round(saving_hours, 4),
                waiting_after_assumption_min=waiting_after,
                priority=round(item.priority, 2),
                discouraged=item.discouraged,
            )
        )

    for step in process.steps:
        if step.step_id not in problem_steps:
            result.append(_no_change_recommendation(step))

    active_saved_min = round(sum(r.active_saved_min for r in result), 4)
    monthly_saving_rub = round(sum(r.monthly_saving_rub for r in result), 2)
    monthly_saving_hours = round(sum(r.monthly_saving_hours for r in result), 4)
    steps_by_id = {s.step_id: s for s in process.steps}
    org_waiting_saved = round(
        sum(
            steps_by_id[r.step_id].waiting_min - r.waiting_after_assumption_min
            for r in result
            if r.step_id in steps_by_id
            and r.waiting_after_assumption_min is not None
        ),
        4,
    )
    has_actual_changes = any(
        r.technology not in (MANUAL, NONE) and r.active_saved_min >= MIN_CASE_SAVING_MIN
        for r in result
    )

    return RecommendationSet(
        process_id=process.process_id,
        recommendations=result,
        active_saved_min=active_saved_min,
        monthly_saving_rub=monthly_saving_rub,
        monthly_saving_hours=monthly_saving_hours,
        org_waiting_saved_min=org_waiting_saved,
        has_actual_changes=has_actual_changes,
    )

def to_dict(result: RecommendationSet) -> dict:
    return {
        "process_id": result.process_id,
        "has_actual_changes": result.has_actual_changes,
        "summary": {
            "active_saved_min": result.active_saved_min,
            "monthly_saving_hours": result.monthly_saving_hours,
            "monthly_saving_rub": result.monthly_saving_rub,
            "organizational_waiting_saved_min": result.org_waiting_saved_min,
        },
        "recommendations": [
            {
                "step_id": r.step_id,
                "step_name": r.step_name,
                "problem": r.problem,
                "evidence": r.evidence,
                "technology": r.technology,
                "arguments": r.arguments,
                "risks_and_limits": r.risks_and_limits,
                "human_control": r.human_control,
                "active_before_min": r.active_before_min,
                "active_after_min": r.active_after_min,
                "active_saved_min": r.active_saved_min,
                "monthly_saving_rub": r.monthly_saving_rub,
                "waiting_after_assumption_min": r.waiting_after_assumption_min,
                "priority": r.priority,
                "discouraged": r.discouraged,
            }
            for r in result.recommendations
        ],
    }

recommendations_to_dict = to_dict
