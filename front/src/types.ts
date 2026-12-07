export type Policy = "allow" | "human_review" | "manual_only";

export interface StepModel {
  step_id: string;
  name: string;
  role: string;
  action_type: string;
  processing_min: number;
  waiting_min: number;
  error_rate?: number | null;
  automation_policy: Policy;
  next_steps: string[];
  description?: string | null;
}

export interface ProcessModel {
  process_id: string;
  name: string;
  description?: string | null;
  monthly_volume: number;
  hourly_cost_rub: number;
  steps: StepModel[];
}

export interface Kpi {
  active_minutes: number;
  waiting_minutes: number;
  cycle_minutes: number;
  monthly_labor_hours: number;
  monthly_labor_cost_rub: number;
}

export interface Problem {
  step_id: string;
  step_name: string;
  priority: number;
  significance: string;
  discouraged: boolean;
  reason: string;
  problem: string;
  evidence: string;
  score: number;
  signals: string[];
}

export interface Recommendation {
  step_id: string;
  step_name?: string;
  technology: string;
  problem?: string | null;           // описание проблемы этапа
  evidence?: string | null;          // основания, по которым проблема найдена
  arguments?: string | null;         // почему выбрана именно эта технология
  risks_and_limits?: string | null;  // риски и ограничения
  human_control?: string | null;     // роль или механизм контроля человеком
  active_before_min: number;
  active_after_min: number;
  active_saved_min?: number;
  monthly_saving_rub?: number;
  monthly_saving_hours?: number;
  waiting_after_assumption_min?: number | null;
  priority?: number;
  discouraged?: boolean;
  effect_status?: string | null;
}

export interface Effect {
  active_saved_min: number;
  active_reduction_percent: number;
  monthly_labor_hours_saved: number;
  monthly_labor_saving_rub: number;
  organizational_waiting_saved_min: number;
  cycle_minutes_after_assumption: number;
  note: string;
}

export interface AnalysisResult {
  process: { process_id: string; name: string };
  verdict: { kind: string; title: string; summary: string };
  kpis_as_is: Kpi;
  problems: { problems: Problem[]; total_score: number; count: number };
  recommendations: { recommendations: Recommendation[] };
  effect: Effect;
  limitations: string[];
}

/** Для каждого показателя времени: либо прямое значение, либо множитель, либо ничего (TO_BE_RULES, п. 4). */
export interface StepOverride {
  step_id: string;
  technology: string;
  rationale: string;
  processing_min?: number;
  waiting_min?: number;
  processing_factor?: number;
  waiting_factor?: number;
  processing_assumption?: string;
  waiting_assumption?: string;
  human_control?: string;
}

export interface ComparisonContext {
  monthly_volume?: number;
  hourly_cost_rub?: number;
}

export interface ToBeModel {
  scenario_id: string;
  process_id: string;
  name: string;
  note?: string;
  comparison_context?: ComparisonContext;
  step_overrides: StepOverride[];
}

export interface Savings {
  active_saved_per_case_min: number;
  cycle_saved_per_case_min: number;
  monthly_labor_hours_saved: number;
  gross_labor_saving_rub_per_month: number;
  active_reduction_percent: number | null;
  cycle_reduction_percent: number | null;
}

export interface StepEffect extends StepOverride {
  as_is: Kpi;
  to_be: Kpi;
  delta: Savings & { waiting_saved_per_case_min: number };
}

export interface EffectResult {
  as_is: Kpi;
  to_be: Kpi;
  delta: Savings;
  comparison_context: { monthly_volume: number; hourly_cost_rub: number };
  steps: StepEffect[];
}
