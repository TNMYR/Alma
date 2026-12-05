import { useNavigate } from "react-router-dom";
import { Layout, TECH, fmt } from "../components";
import type { StageAvailability } from "../components";
import type { ProcessModel, StepOverride, ToBeModel } from "../types";

const num = (v: string): number | undefined => (v.trim() === "" || isNaN(Number(v)) ? undefined : Math.max(0, Number(v)));

export default function ToBe({
  process, toBe, onChange, available,
}: { process: ProcessModel; toBe: ToBeModel; onChange: (t: ToBeModel) => void; available?: StageAvailability }) {
  const nav = useNavigate();
  const byId = Object.fromEntries(process.steps.map((s) => [s.step_id, s]));

  const patch = (id: string, p: Partial<StepOverride>) =>
    onChange({ ...toBe, step_overrides: toBe.step_overrides.map((o) => (o.step_id === id ? { ...o, ...p } : o)) });
  const ctx = (p: NonNullable<ToBeModel["comparison_context"]>) =>
    onChange({ ...toBe, comparison_context: { ...toBe.comparison_context, ...p } });

  return (
    <Layout current="/to-be" title={toBe.name} available={available}>
      {toBe.note && <p className="muted lead">{toBe.note}</p>}

      <div className="card">
        <h2>Условия сравнения</h2>
        <div className="row">
          <label>Заявок в месяц
            <input type="number" min={1} value={toBe.comparison_context?.monthly_volume ?? ""} placeholder={String(process.monthly_volume)}
              onChange={(e) => ctx({ monthly_volume: num(e.target.value) })} />
          </label>
          <label>Стоимость часа, ₽
            <input type="number" min={0} value={toBe.comparison_context?.hourly_cost_rub ?? ""} placeholder={String(process.hourly_cost_rub)}
              onChange={(e) => ctx({ hourly_cost_rub: num(e.target.value) })} />
          </label>
        </div>
      </div>

      {toBe.step_overrides.map((o) => {
        const s = byId[o.step_id];
        return (
          <div key={o.step_id} className="card">
            <b>{o.step_id} · {s?.name}</b>
            <div className="row wrap">
              <label>Технология
                <select value={o.technology} onChange={(e) => patch(o.step_id, { technology: e.target.value })}>
                  {Object.entries(TECH).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
              </label>
              <label>Работа, мин <span className="muted">(было {fmt(s?.processing_min)})</span>
                <input type="number" min={0} step="0.5" value={o.processing_min ?? ""} placeholder={String(s?.processing_min ?? "")}
                  onChange={(e) => patch(o.step_id, { processing_min: num(e.target.value) })} />
              </label>
              <label>Ожидание, мин <span className="muted">(было {fmt(s?.waiting_min)})</span>
                <input type="number" min={0} step="0.5" value={o.waiting_min ?? ""} placeholder={String(s?.waiting_min ?? "")}
                  onChange={(e) => patch(o.step_id, { waiting_min: num(e.target.value) })} />
              </label>
            </div>
            <label>Обоснование
              <textarea rows={2} value={o.rationale} onChange={(e) => patch(o.step_id, { rationale: e.target.value })} />
            </label>
            {o.human_control && <p className="muted">Контроль человека: {o.human_control}</p>}
          </div>
        );
      })}

      <div className="row">
        <button onClick={() => nav("/comparison")}>Сравнить As-Is и To-Be</button>
        <button className="ghost" onClick={() => nav("/recommendations")}>Назад</button>
      </div>
    </Layout>
  );
}
