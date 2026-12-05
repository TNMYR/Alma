import { useMemo, useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";

import type { ProcessModel, StepOverride, ToBeModel } from "../types";
import ProcessGraph from "../widgets/ProcessGraph";
import { Layout, TECH, fmt } from "../components";
import type { StageAvailability } from "../components";
import { ErrorBox, Layout, POLICY, TECH, fmt } from "../components";
import { NO_AUTOMATION, allowedTech, resolveStep, validateScenario } from "../scenario";
import type { ResolvedStep } from "../scenario";

const num = (v: string): number | undefined => (v.trim() === "" ? undefined : Number(v));

function Field({ label, hint, error, children }: { label: string; hint?: string; error?: string; children: ReactNode }) {
  return (
    <label>
      <span>{label}{hint && <span className="muted"> {hint}</span>}</span>
      {children}
      {error && <span className="field-error" role="alert">{error}</span>}
    </label>
  );
}

export default function ToBe({ process, toBe, onChange, onReset }: {
  process: ProcessModel;
  toBe: ToBeModel;
  onChange: (t: ToBeModel) => void;
  onReset: () => void;
}) {
  const nav = useNavigate();
  const [attempted, setAttempted] = useState(false);
  const issues = useMemo(() => validateScenario(process, toBe), [process, toBe]);

  const find = (id: string) => toBe.step_overrides.find((o) => o.step_id === id);
  const patch = (id: string, p: Partial<StepOverride>) => {
    const step_overrides = find(id)
      ? toBe.step_overrides.map((o) => (o.step_id === id ? { ...o, ...p } : o))
      : [...toBe.step_overrides, { step_id: id, technology: "none", rationale: "", ...p }];
    onChange({ ...toBe, step_overrides });
  };
  const setCtx = (p: NonNullable<ToBeModel["comparison_context"]>) =>
    onChange({ ...toBe, comparison_context: { ...toBe.comparison_context, ...p } });

  const ctx = toBe.comparison_context;
  const ctxOn = ctx?.monthly_volume !== undefined || ctx?.hourly_cost_rub !== undefined;
  const resolved: Record<string, ResolvedStep> = Object.fromEntries(
    process.steps.map((s) => [s.step_id, resolveStep(s, find(s.step_id))])
  );
  const anyChange = Object.values(resolved).some((r) => r.touched);

  function goCompare() {
    if (issues.list.length) {
      setAttempted(true);
      return;
    }
    nav("/comparison");
  }

  return (
    <Layout current="/to-be" title={toBe.name} available={available}>
      {toBe.note && <p className="muted lead">{toBe.note}</p>}

      <div className="card">
        <h2>Схема To-Be</h2>
        <p className="muted">
          Структура процесса не меняется: те же этапы и связи. Изменённые параметры отображаются на узлах
          (было → стало).{!anyChange && " Сейчас сценарий совпадает с As-Is."}
        </p>
        <ProcessGraph steps={process.steps} resolved={resolved} />
      </div>

      <div className="card">
        <div className="row between">
          <h2>Условия сравнения</h2>
          {ctxOn && <span className="tag">сценарные условия включены</span>}
        </div>
        <p className="muted">
          Необязательно. Задайте объём и ставку, чтобы сравнить при других условиях — они применятся и к As-Is, и к To-Be.
          Время на одну заявку от них не зависит.
        </p>
        <div className="row">
          <Field label="Заявок в месяц" hint={`(в As-Is: ${process.monthly_volume})`} error={issues.volume}>
            <input type="number" min={1} step={1} value={ctx?.monthly_volume ?? ""} placeholder={String(process.monthly_volume)}
              aria-invalid={!!issues.volume} onChange={(e) => setCtx({ monthly_volume: num(e.target.value) })} />
          </Field>
          <Field label="Стоимость часа, ₽" hint={`(в As-Is: ${process.hourly_cost_rub})`} error={issues.rate}>
            <input type="number" min={0} value={ctx?.hourly_cost_rub ?? ""} placeholder={String(process.hourly_cost_rub)}
              aria-invalid={!!issues.rate} onChange={(e) => setCtx({ hourly_cost_rub: num(e.target.value) })} />
          </Field>
          {ctxOn && (
            <button className="ghost" onClick={() => onChange({ ...toBe, comparison_context: undefined })}>
              Вернуть исходные условия
            </button>
          )}
        </div>
      </div>

      <h2>Параметры этапов</h2>
      {process.steps.map((s) => {
        const o = find(s.step_id);
        const err = issues.steps[s.step_id] ?? {};
        const r = resolved[s.step_id];
        const manualOnly = s.automation_policy === "manual_only";
        const tech = o?.technology ?? "none";
        const allowed = allowedTech(s);
        const options = allowed.includes(tech) ? allowed : [tech, ...allowed];
        const pLocked = manualOnly && o?.processing_min === undefined && o?.processing_factor === undefined;
        const automated = !NO_AUTOMATION.includes(tech);

        return (
          <div key={s.step_id} className="card">
            <div className="row between">
              <b>{s.step_id} · {s.name}</b>
              <span className={`tag${s.automation_policy === "allow" ? "" : " policy"}`}>{POLICY[s.automation_policy]}</span>
            </div>
            <p className="muted">{s.role}</p>
            {manualOnly && (
              <p className="muted">
                Этап выполняет человек: автоматизацию и сокращение активного времени выбрать нельзя.
                Ожидание можно менять только как организационное допущение (например, очередь).
              </p>
            )}

            <Field label="Технология" error={err.technology}>
              <select value={tech} aria-invalid={!!err.technology} onChange={(e) => patch(s.step_id, { technology: e.target.value })}>
                {options.map((k) => <option key={k} value={k}>{TECH[k] ?? k}</option>)}
              </select>
            </Field>

            {s.automation_policy === "human_review" && (
              <Field label="Контроль человеком" hint={automated ? "(обязательно при автоматизации)" : "(при автоматизации — роль или механизм проверки)"} error={err.human_control}>
                <input type="text" value={o?.human_control ?? ""} aria-invalid={!!err.human_control}
                  placeholder="Например: юрист подтверждает результат"
                  onChange={(e) => patch(s.step_id, { human_control: e.target.value })} />
              </Field>
            )}

            <div className="subgrid">
              <div>
                <p><b>Работа</b> <span className="muted">(было {fmt(s.processing_min)} мин)</span></p>
                <div className="row">
                  <Field label="Минуты" error={err.processing}>
                    <input type="number" min={0} step="0.5" value={o?.processing_min ?? ""} placeholder={String(s.processing_min)}
                      disabled={pLocked || (o?.processing_factor !== undefined && o?.processing_min === undefined)}
                      aria-invalid={!!err.processing}
                      onChange={(e) => patch(s.step_id, { processing_min: num(e.target.value) })} />
                  </Field>
                  <Field label="или множитель ×">
                    <input type="number" min={0} step="0.05" value={o?.processing_factor ?? ""} placeholder="1"
                      disabled={pLocked || (o?.processing_min !== undefined && o?.processing_factor === undefined)}
                      onChange={(e) => patch(s.step_id, { processing_factor: num(e.target.value) })} />
                  </Field>
                </div>
                {r.processingChanged && (
                  <Field label="Допущение по активному времени" hint="(обязательно)" error={err.processing_assumption}>
                    <input type="text" value={o?.processing_assumption ?? ""} aria-invalid={!!err.processing_assumption}
                      placeholder="Почему изменилось время работы"
                      onChange={(e) => patch(s.step_id, { processing_assumption: e.target.value })} />
                  </Field>
                )}
                <p className="muted">Итого: {fmt(r.processing)} мин</p>
              </div>

              <div>
                <p><b>Ожидание</b> <span className="muted">(было {fmt(s.waiting_min)} мин)</span></p>
                <div className="row">
                  <Field label="Минуты" error={err.waiting}>
                    <input type="number" min={0} step="0.5" value={o?.waiting_min ?? ""} placeholder={String(s.waiting_min)}
                      disabled={o?.waiting_factor !== undefined && o?.waiting_min === undefined}
                      aria-invalid={!!err.waiting}
                      onChange={(e) => patch(s.step_id, { waiting_min: num(e.target.value) })} />
                  </Field>
                  <Field label="или множитель ×">
                    <input type="number" min={0} step="0.05" value={o?.waiting_factor ?? ""} placeholder="1"
                      disabled={o?.waiting_min !== undefined && o?.waiting_factor === undefined}
                      onChange={(e) => patch(s.step_id, { waiting_factor: num(e.target.value) })} />
                  </Field>
                </div>
                {r.waitingChanged && (
                  <Field label="Допущение по ожиданию" hint="(обязательно)" error={err.waiting_assumption}>
                    <input type="text" value={o?.waiting_assumption ?? ""} aria-invalid={!!err.waiting_assumption}
                      placeholder="Почему изменилось ожидание"
                      onChange={(e) => patch(s.step_id, { waiting_assumption: e.target.value })} />
                  </Field>
                )}
                <p className="muted">Итого: {fmt(r.waiting)} мин. Ожидание не выводится из сокращения работы автоматически.</p>
              </div>
            </div>

            <Field label="Обоснование" hint={o ? undefined : "(для этапа без изменений можно оставить пустым)"} error={err.rationale}>
              <textarea rows={2} value={o?.rationale ?? ""} aria-invalid={!!err.rationale}
                onChange={(e) => patch(s.step_id, { rationale: e.target.value })} />
            </Field>
          </div>
        );
      })}

      {attempted && issues.list.length > 0 && (
        <ErrorBox text={`Исправьте ошибки перед сравнением:\n${issues.list.join("\n")}`} />
      )}
      <div className="row">
        <button onClick={goCompare}>Сравнить As-Is и To-Be</button>
        <button className="ghost" onClick={onReset}>Сбросить к рекомендации</button>
        <button className="ghost" onClick={() => nav("/recommendations")}>Назад</button>
      </div>
    </Layout>
  );
}
