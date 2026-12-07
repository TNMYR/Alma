import { TECH } from "./components";
import type { ProcessModel, StepModel, StepOverride, ToBeModel } from "./types";

/** Технологии, не заменяющие человека. */
export const NO_AUTOMATION = ["none", "manual"];
const EPS = 1e-9;

/** manual_only: допустимы только manual / none (TO_BE_RULES, п. 7). */
export const allowedTech = (s: StepModel): string[] =>
  s.automation_policy === "manual_only" ? NO_AUTOMATION : Object.keys(TECH);

const isBad = (v: number) => !Number.isFinite(v) || v < 0;

interface TimeState { value: number; changed: boolean; error?: string }

/** Разбор одного показателя: прямое значение XOR множитель; множитель применяется к исходному времени. */
function timeState(orig: number, direct?: number, factor?: number): TimeState {
  if (direct !== undefined && factor !== undefined)
    return { value: orig, changed: true, error: "Укажите либо минуты, либо множитель — не оба сразу" };
  if (direct !== undefined) {
    if (isBad(direct)) return { value: orig, changed: true, error: "Значение должно быть неотрицательным числом" };
    return { value: direct, changed: Math.abs(direct - orig) > EPS };
  }
  if (factor !== undefined) {
    if (isBad(factor)) return { value: orig, changed: true, error: "Множитель должен быть неотрицательным числом" };
    const value = orig * factor;
    return { value, changed: Math.abs(value - orig) > EPS };
  }
  return { value: orig, changed: false };
}

function inspect(s: StepModel, o: StepOverride) {
  const p = timeState(s.processing_min, o.processing_min, o.processing_factor);
  const w = timeState(s.waiting_min, o.waiting_min, o.waiting_factor);
  const active =
    o.technology !== "none" || p.changed || w.changed || !!o.rationale?.trim() || !!o.human_control?.trim();
  return { p, w, active };
}

export interface ResolvedStep {
  technology: string;
  processing: number;
  waiting: number;
  processingChanged: boolean;
  waitingChanged: boolean;
  touched: boolean;
}

/** Итоговые параметры этапа в To-Be (для графа и подсказок). */
export function resolveStep(s: StepModel, o?: StepOverride): ResolvedStep {
  if (!o)
    return { technology: "none", processing: s.processing_min, waiting: s.waiting_min, processingChanged: false, waitingChanged: false, touched: false };
  const { p, w } = inspect(s, o);
  const processingChanged = p.changed && !p.error;
  const waitingChanged = w.changed && !w.error;
  return {
    technology: o.technology,
    processing: p.value,
    waiting: w.value,
    processingChanged,
    waitingChanged,
    touched: processingChanged || waitingChanged || !NO_AUTOMATION.includes(o.technology),
  };
}

export type FieldName =
  | "technology" | "rationale" | "processing" | "waiting"
  | "processing_assumption" | "waiting_assumption" | "human_control";
export type FieldErrors = Partial<Record<FieldName, string>>;

export interface ScenarioIssues {
  volume?: string;
  rate?: string;
  steps: Record<string, FieldErrors>;
  list: string[];
}

export function validateScenario(process: ProcessModel, toBe: ToBeModel): ScenarioIssues {
  const steps: Record<string, FieldErrors> = {};
  const list: string[] = [];
  const out: ScenarioIssues = { steps, list };

  const ctx = toBe.comparison_context;
  const v = ctx?.monthly_volume;
  if (v !== undefined && (!Number.isInteger(v) || v < 1)) {
    out.volume = "Объём заявок — целое число от 1";
    list.push(`Заявок в месяц: ${out.volume.toLowerCase()}`);
  }
  const r = ctx?.hourly_cost_rub;
  if (r !== undefined && (!Number.isFinite(r) || r < 0)) {
    out.rate = "Стоимость часа не может быть отрицательной";
    list.push(`Стоимость часа: ${out.rate.toLowerCase()}`);
  }

  const byId = new Map(process.steps.map((s) => [s.step_id, s]));
  const seen = new Set<string>();
  for (const o of toBe.step_overrides) {
    const s = byId.get(o.step_id);
    if (!s) { list.push(`Этап ${o.step_id} отсутствует в процессе As-Is`); continue; }
    if (seen.has(o.step_id)) { list.push(`Этап ${o.step_id} указан в сценарии несколько раз`); continue; }
    seen.add(o.step_id);

    const { p, w, active } = inspect(s, o);
    if (!active) continue;
    const e: FieldErrors = {};

    if (!(o.technology in TECH)) e.technology = "Неизвестная технология";
    else if (!allowedTech(s).includes(o.technology))
      e.technology = "Для этапа manual_only допустимы только «Вручную» и «Без изменений»";

    if (p.error) e.processing = p.error;
    else if (p.changed && s.automation_policy === "manual_only")
      e.processing = "Этап manual_only: активное время за счёт автоматизации менять нельзя";
    else if (p.changed && !o.processing_assumption?.trim())
      e.processing_assumption = "Объясните, почему изменилось активное время";

    if (w.error) e.waiting = w.error;
    else if (w.changed && !o.waiting_assumption?.trim())
      e.waiting_assumption = "Объясните, почему изменилось ожидание: это отдельное допущение, оно не следует из сокращения работы";

    if (s.automation_policy === "human_review" && !NO_AUTOMATION.includes(o.technology) && !o.human_control?.trim())
      e.human_control = "Для этапа human_review укажите роль или механизм контроля человеком";

    if (!o.rationale?.trim()) e.rationale = "Укажите обоснование";

    if (Object.keys(e).length) {
      steps[o.step_id] = e;
      list.push(`${s.step_id} · ${s.name}: ${Object.values(e).join("; ")}`);
    }
  }
  return out;
}

/** Готовит сценарий к отправке: только значимые этапы, только заполненные поля, без «пустых» изменений. */
export function normalizeToBe(process: ProcessModel, toBe: ToBeModel): ToBeModel {
  const overrides: StepOverride[] = [];
  for (const s of process.steps) {
    const o = toBe.step_overrides.find((x) => x.step_id === s.step_id);
    if (!o) continue;
    const { p, w, active } = inspect(s, o);
    if (!active) continue;

    const out: StepOverride = { step_id: s.step_id, technology: o.technology, rationale: (o.rationale ?? "").trim() };
    if (p.changed) {
      if (o.processing_min !== undefined) out.processing_min = o.processing_min;
      else if (o.processing_factor !== undefined) out.processing_factor = o.processing_factor;
      const a = o.processing_assumption?.trim();
      if (a) out.processing_assumption = a;
    }
    if (w.changed) {
      if (o.waiting_min !== undefined) out.waiting_min = o.waiting_min;
      else if (o.waiting_factor !== undefined) out.waiting_factor = o.waiting_factor;
      const a = o.waiting_assumption?.trim();
      if (a) out.waiting_assumption = a;
    }
    const hc = o.human_control?.trim();
    if (hc) out.human_control = hc;
    overrides.push(out);
  }

  const ctx: NonNullable<ToBeModel["comparison_context"]> = {};
  if (toBe.comparison_context?.monthly_volume !== undefined) ctx.monthly_volume = toBe.comparison_context.monthly_volume;
  if (toBe.comparison_context?.hourly_cost_rub !== undefined) ctx.hourly_cost_rub = toBe.comparison_context.hourly_cost_rub;

  return {
    scenario_id: toBe.scenario_id,
    process_id: process.process_id,
    name: toBe.name,
    ...(toBe.note ? { note: toBe.note } : {}),
    ...(Object.keys(ctx).length ? { comparison_context: ctx } : {}),
    step_overrides: overrides,
  };
}

const isNum = (x: unknown): x is number => typeof x === "number" && Number.isFinite(x);

/** Проверка числовых полей загружаемого процесса до отправки на backend. Структуру и схему проверяет backend. */
export function checkProcessNumbers(raw: unknown): string[] {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) return ["Корень JSON должен быть объектом"];
  const p = raw as Record<string, unknown>;
  const errs: string[] = [];
  if (p.monthly_volume !== undefined && !(isNum(p.monthly_volume) && Number.isInteger(p.monthly_volume) && p.monthly_volume >= 1))
    errs.push("monthly_volume: должно быть целое число от 1");
  if (p.hourly_cost_rub !== undefined && !(isNum(p.hourly_cost_rub) && p.hourly_cost_rub >= 0))
    errs.push("hourly_cost_rub: не может быть отрицательным");
  if (Array.isArray(p.steps)) {
    for (const st of p.steps) {
      if (typeof st !== "object" || st === null) continue;
      const s = st as Record<string, unknown>;
      const id = String(s.step_id ?? "?");
      for (const f of ["processing_min", "waiting_min"]) {
        if (s[f] !== undefined && !(isNum(s[f]) && (s[f] as number) >= 0))
          errs.push(`Этап ${id}, ${f}: должно быть неотрицательным числом`);
      }
    }
  }
  return errs;
}
