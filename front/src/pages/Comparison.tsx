import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { compare } from "../api";
import { ErrorBox, Layout, Loading, TECH, fmt, rub } from "../components";
import type { StageAvailability } from "../components";
import type { EffectResult, ProcessModel, ToBeModel } from "../types";

export default function Comparison({
  process, toBe, available,
}: { process: ProcessModel; toBe: ToBeModel; available?: StageAvailability }) {
  const [data, setData] = useState<EffectResult | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    setData(null);
    setError("");
    compare(process, toBe).then((d) => alive && setData(d)).catch((e) => alive && setError(e.message));
    return () => { alive = false; };
  }, [process, toBe]);

  const names = Object.fromEntries(process.steps.map((s) => [s.step_id, s.name]));
  const pct = (v: number | null) => (v == null ? "" : ` (−${fmt(v)}%)`);

  return (
    <Layout current="/comparison" title="Сравнение As-Is и To-Be" available={available}>
      {error && <ErrorBox text={error} />}
      {!data && !error && <Loading text="Считаем эффект" />}
      {data && (
        <>
          <div className="card success">
            <h2>Валовая экономия: {rub(data.delta.gross_labor_saving_rub_per_month)} в месяц</h2>
            <p>
              {fmt(data.delta.monthly_labor_hours_saved)} ч труда в месяц; активное время −{fmt(data.delta.active_saved_per_case_min)} мин
              {pct(data.delta.active_reduction_percent)}, цикл −{fmt(data.delta.cycle_saved_per_case_min)} мин{pct(data.delta.cycle_reduction_percent)}.
            </p>
            <p className="muted">
              Расчёт для {data.comparison_context.monthly_volume.toLocaleString("ru-RU")} заявок/мес и {data.comparison_context.hourly_cost_rub} ₽/час.
              Стоимость внедрения и сопровождения не учтена.
            </p>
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
          <div className="row">
            <Link to="/to-be"><button className="ghost">Изменить допущения</button></Link>
          </div>
        </>
      )}
    </Layout>
  );
}
