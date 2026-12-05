"""Базовые пороги экспертной системы — единый источник констант.

Числа подобраны под P001–P003: P001/P002 должны дать улучшения, P003 —
«проблем нет». Любое изменение здесь влияет на все решения.
"""

WAITING_BOTTLENECK_MIN = 30.0
ACTIVE_BOTTLENECK_MIN = 15.0
SHARE_BOTTLENECK_THRESHOLD = 0.15
MINOR_SHARE_THRESHOLD = 0.05
FAST_STEP_MIN = 5.0
HIGH_ERROR_RATE = 0.05
LOW_ERROR_RATE = 0.02
DOMINANT_SHARE = 0.5

WEIGHT_WAITING_BOTTLENECK = 3.0
WEIGHT_ACTIVE_BOTTLENECK = 3.0
WEIGHT_SHARE_BOTTLENECK = 2.0
WEIGHT_SIMPLE_POTENTIAL = 2.0
WEIGHT_HIGH_ERROR = 2.0
WEIGHT_DOMINANT_WAITING = 1.0

SCORE_HIGH = 5.0
SCORE_MEDIUM = 3.0

MIN_MONTHLY_SAVING_RUB = 10000.0
ESTIMATE_REDUCTION_SHARE = 0.3
MIN_CASE_SAVING_MIN = 1.0
BALANCED_ACTIVE_LIMIT_MIN = 5.0
BALANCED_WAITING_LIMIT_MIN = 10.0

HUMAN_REVIEW_MAX_REDUCTION = 0.5
ALLOW_RESIDUAL_SHARE = 0.2
HUMAN_REVIEW_REDUCTION = 0.4


def all_thresholds() -> dict[str, float]:
    """Все пороги и веса — для раскрытия методики в отчёте."""
    out = {
        "waiting_bottleneck_min": WAITING_BOTTLENECK_MIN,
        "active_bottleneck_min": ACTIVE_BOTTLENECK_MIN,
        "share_bottleneck_threshold": SHARE_BOTTLENECK_THRESHOLD,
        "minor_share_threshold": MINOR_SHARE_THRESHOLD,
        "fast_step_min": FAST_STEP_MIN,
        "high_error_rate": HIGH_ERROR_RATE,
        "low_error_rate": LOW_ERROR_RATE,
        "dominant_share": DOMINANT_SHARE,
        "weight_waiting_bottleneck": WEIGHT_WAITING_BOTTLENECK,
        "weight_active_bottleneck": WEIGHT_ACTIVE_BOTTLENECK,
        "weight_share_bottleneck": WEIGHT_SHARE_BOTTLENECK,
        "weight_high_error": WEIGHT_HIGH_ERROR,
        "weight_dominant_waiting": WEIGHT_DOMINANT_WAITING,
        "score_high": SCORE_HIGH,
        "score_medium": SCORE_MEDIUM,
        "min_monthly_saving_rub": MIN_MONTHLY_SAVING_RUB,
        "estimate_reduction_share": ESTIMATE_REDUCTION_SHARE,
    }
    out.update({
        "min_case_saving_min": MIN_CASE_SAVING_MIN,
        "balanced_active_limit_min": BALANCED_ACTIVE_LIMIT_MIN,
        "balanced_waiting_limit_min": BALANCED_WAITING_LIMIT_MIN,
        "human_review_max_reduction": HUMAN_REVIEW_MAX_REDUCTION,
        "human_review_reduction": HUMAN_REVIEW_REDUCTION,
        "allow_residual_share": ALLOW_RESIDUAL_SHARE,
    })
    return out
