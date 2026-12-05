import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { compare } from "../api";
import { ErrorBox, Layout, Loading, TECH, fmt, rub } from "../components";

import type { EffectResult, ProcessModel, ToBeModel } from "../types";
import type { StageAvailability } from "../components";
import { normalizeToBe, resolveStep, validateScenario } from "../scenario";
import ComparisonChart from "../widgets/ComparisonChart";
import ProcessGraph from "../widgets/ProcessGraph";

/** Сокращение показываем с «−», рост — с «+». */
const minus = (v: number) => (v < 0 ? `+${fmt(-v)}` : `−${fmt(v)}`);
const pct = (v: number | null) => (v == null || v === 0 ? "" : ` (${v > 0 ? "−" : "+"}${fmt(Math.abs(v))}%)`);

export default function Comparison({
  process, toBe, available,
}: { process: ProcessModel; toBe: ToBeModel; available?: StageAvailability }) {
  const [data, setData] = useState<EffectResult | null>(null);
  const [error, setError] = useState("");

  const normalized = useMemo(() => normalizeToBe(process, toBe), [process, toBe]);
  const resolved = useMemo(
    () => Object.fromEntries(process.steps.map((s) => [s.step_id, resolveStep(s, normalized.step_overrides.find((o) => o.step_id === s.step_id))])),
    [process, normalized]
  );

  useEffect(() => {
    let alive = true;
    setData(null);
    setError("");
    const issues = validateScenario(process, toBe);
    if (issues.list.length) {
      setError(`Сценарий содержит ошибки, расчёт не запущен:\n${issues.list.join("\n")}`);
    } else {
      compare(process, normalized).then((d) => alive && setData(d)).catch((e) => alive && setError(e.message));
    }
    return () => { alive = false; };
  }, [process, toBe, normalized]);

  const names = Object.fromEntries(process.steps.map((s) => [s.step_id, s.name]));
  const noChange = !!data && data.delta.active_saved_per_case_min === 0
    && data.delta.cycle_saved_per_case_min === 0 && data.delta.gross_labor_saving_rub_per_month === 0;
  const ctxChanged = !!data && (data.comparison_context.monthly_volume !== process.monthly_volume
    || data.comparison_context.hourly_cost_rub !== process.hourly_cost_rub);
  const documented = data?.steps.filter((s) => s.rationale || s.processing_assumption || s.waiting_assumption || s.human_control) ?? [];

  return (
    <Layout current="/comparison" title="Сравнение As-Is и To-Be" available={available}>
      {error && <ErrorBox text={error} />}
      {!data && !error && <Loading text="Считаем эффект" />}
      {data && (
        <>
          {noChange ? (
            <div className="card success">
              <h2>Процесс не требует изменений</h2>
              <p>Показатели As-Is и To-Be совпадают: сценарий сохраняет исходные параметры.</p>
            </div>
          ) : (
            <div className={`card ${data.delta.gross_labor_saving_rub_per_month < 0 ? "warn" : "success"}`}>
              <h2>
                {data.delta.gross_labor_saving_rub_per_month < 0
                  ? `Рост затрат: ${rub(-data.delta.gross_labor_saving_rub_per_month)} в месяц`
                  : `Валовая экономия: ${rub(data.delta.gross_labor_saving_rub_per_month)} в месяц`}
              </h2>
              <p>
                {fmt(data.delta.monthly_labor_hours_saved)} ч труда в месяц; активное время {minus(data.delta.active_saved_per_case_min)} мин
                {pct(data.delta.active_reduction_percent)}, цикл {minus(data.delta.cycle_saved_per_case_min)} мин{pct(data.delta.cycle_reduction_percent)}.
              </p>
            </div>
          )}

          <div className="card quiet">
            <div className="row between">
              <p className="muted">
                Расчёт для {data.comparison_context.monthly_volume.toLocaleString("ru-RU")} заявок/мес и {data.comparison_context.hourly_cost_rub} ₽/час.
                Стоимость внедрения и сопровождения не учтена. Эффект — гипотеза на основе допущений сценария, а не подтверждённый результат.
              </p>
              {ctxChanged && <span className="tag">сценарные условия включены</span>}
            </div>
            {ctxChanged && (
              <p className="muted">Условия отличаются от исходного процесса ({process.monthly_volume.toLocaleString("ru-RU")} заявок/мес, {process.hourly_cost_rub} ₽/час) и применены и к As-Is, и к To-Be.</p>
            )}
          </div>

          <div className="card">
            <h2>Время: As-Is и To-Be</h2>
            <ComparisonChart result={data} />
          </div>

          <div className="card table-wrap">
            <table>
              <thead><tr><th></th><th>As-Is</th><th>To-Be</th></tr></thead>
              <tbody>
                <tr><td>Активное время, мин</td><td>{fmt(data.as_is.active_minutes)}</td><td>{fmt(data.to_be.active_minutes)}</td></tr>
                <tr><td>Ожидание, мин</td><td>{fmt(data.as_is.waiting_minutes)}</td><td>{fmt(data.to_be.waiting_minutes)}</td></tr>
                <tr><td>Цикл, мин</td><td>{fmt(data.as_is.cycle_minutes)}</td><td>{fmt(data.to_be.cycle_minutes)}</td></tr>
                <tr><td>Трудозатраты, ч/мес</td><td>{fmt(data.as_is.monthly_labor_hours)}</td><td>{fmt(data.to_be.monthly_labor_hours)}</td></tr>
                <tr><td>Стоимость труда, ₽/мес</td><td>{fmt(data.as_is.monthly_labor_cost_rub, 0)}</td><td>{fmt(data.to_be.monthly_labor_cost_rub, 0)}</td></tr>
              </tbody>
            </table>
          </div>

          <div className="card">
            <h2>To-Be на схеме процесса</h2>
            <p className="muted">Те же этапы и связи, что в As-Is.</p>
            <ProcessGraph steps={process.steps} resolved={resolved} />
          </div>

          {data.steps.length > 0 && (
            <>
              <h2>По этапам</h2>
              <div className="card table-wrap">
                <table>
                  <thead><tr><th>Этап</th><th>Технология</th><th>Работа, мин</th><th>Ожидание, мин</th><th>Экономия, ₽/мес</th></tr></thead>
                  <tbody>
                    {data.steps.map((s) => (
                      <tr key={s.step_id}>
                        <td>{s.step_id} · {names[s.step_id]}</td>
                        <td>{TECH[s.technology] ?? s.technology}</td>
                        <td>{fmt(s.as_is.active_minutes)} → {fmt(s.to_be.active_minutes)}</td>
                        <td>{fmt(s.as_is.waiting_minutes)} → {fmt(s.to_be.waiting_minutes)}</td>
                        <td>{fmt(s.delta.gross_labor_saving_rub_per_month, 0)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}

          {documented.length > 0 && (
            <details className="card">
              <summary>Обоснования и допущения</summary>
              {documented.map((s) => (
                <div key={s.step_id} className="rec-block">
                  <h4>{s.step_id} · {names[s.step_id]}</h4>
                  <ul>
                    {s.rationale && <li>Обоснование: {s.rationale}</li>}
                    {s.processing_assumption && <li>Допущение по работе: {s.processing_assumption}</li>}
                    {s.waiting_assumption && <li>Допущение по ожиданию: {s.waiting_assumption}</li>}
                    {s.human_control && <li>Контроль человеком: {s.human_control}</li>}
                  </ul>
                </div>
              ))}
            </details>
          )}

          <div className="row">
            <Link to="/to-be"><button className="ghost">Изменить допущения</button></Link>
          </div>
        </>
      )}
    </Layout>
  );
}
