export type AutomationPolicy = "allow" | "human_review" | "manual_only";

export type ActionType =
    | "data_entry"
    | "document_analysis"
    | "rule_check"
    | "expert_judgment"
    | "approval"
    | "notification"
    | "data_lookup"
    | "reporting";

export interface Step {
    step_id: string;
    name: string;
    role: string;
    action_type: ActionType;
    processing_min: number;
    waiting_min: number;
    error_rate?: number;
    automation_policy: AutomationPolicy;
    next_steps: string[];
    description?: string;
}

export interface ProcessModel {
    process_id: string;
    name: string;
    description?: string;
    monthly_volume: number;
    hourly_cost_rub: number;
    steps: Step[];
}

export interface Kpi {
    active_minutes: number;
    waiting_minutes: number;
    cycle_minutes: number;
    labor_hours: number;
    labor_cost_rub: number;
}

export interface Recommendation {
    step_id: string;
    problem: string;
    signals: string[];
    technology: "rules" | "api" | "rpa" | "ml" | "genai" | "manual" | "none";
    arguments: string[];
    risks: string[];
    assumptions: string[];
    effect_status: "hypothesis" | "calculated";
}

export interface AnalysisResult {
    process_id: string;
    problems: Recommendation[];
    no_changes_needed: boolean;
    no_changes_reason?: string;
    kpi_as_is: Kpi;
}

export interface ToBeStepOverride {
    step_id: string;
    processing_min?: number;
    waiting_min?: number;
    technology?: Recommendation["technology"];
}

export interface ToBeModel {
    process_id: string;
    overrides: ToBeStepOverride[];
}

export interface ComparisonResult {
    kpi_as_is: Kpi;
    kpi_to_be: Kpi;
    gross_saving_rub: number;
    active_saving_min_per_case: number;
}