"""Публичный API экспертной системы — слой «что не так и что предложить».

Вход — процесс As-Is (``process.schema.json``), выход — детерминированный
отчёт с KPI, проблемами, значимостью, рекомендациями и эффектом.
LLM не используется: все решения воспроизводимы.
"""

from __future__ import annotations

from .analysis_report import AnalysisReport, analyze_process, build_report
from .analyzer import analyze, analyze_json
from .contracts import (
    ActionType,
    AutomationPolicy,
    ComparisonContext,
    ProcessIn,
    ScenarioIn,
    StepIn,
    StepOverride,
    Technology,
)
from .feature_extractor import ProcessFeatures, StepMetrics, extract
from .priority_analyzer import PrioritizedProblem, PriorityReport, prioritize
from .problem_detector import (
    EvidenceItem,
    Problem,
    ProblemReport,
    SignalKind,
    detect,
)
from .recommendations import RecommendationSet, build_recommendations
from .technology_selector import StepTechnology, select_technology
from .thresholds import all_thresholds

__all__ = [
    "ActionType",
    "AnalysisReport",
    "AutomationPolicy",
    "ComparisonContext",
    "EvidenceItem",
    "PrioritizedProblem",
    "PriorityReport",
    "Problem",
    "ProblemReport",
    "ProcessFeatures",
    "ProcessIn",
    "RecommendationSet",
    "ScenarioIn",
    "SignalKind",
    "StepIn",
    "StepMetrics",
    "StepOverride",
    "StepTechnology",
    "Technology",
    "all_thresholds",
    "analyze",
    "analyze_json",
    "analyze_process",
    "build_recommendations",
    "build_report",
    "detect",
    "extract",
    "prioritize",
    "select_technology",
]
