import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { generateToBe } from "../api";
import { ErrorBox, KpiGrid, Layout, TECH, fmt, rub } from "../components";
import type { AnalysisResult, ProcessModel, ToBeModel } from "../types";

export default function Recommendations({
  process, analysis, onToBeCreated,
}: { process: ProcessModel; analysis: AnalysisResult; onToBeCreated: (t: ToBeModel) => void }) {
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const names = Object.fromEntries(process.steps.map((s) => [s.step_id, s.name]));
  const recs = analysis.recommendations.recommendations;
  const e = analysis.effect;
  const changed = recs.filter((r) => r.technology !== "none" && r.technology !== "manual");

  async function build() {
    setBusy(true);
    setError("");
    try {
      onToBeCreated(await generateToBe(process));
      nav("/to-be");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Layout current="/recommendations" title="Рекомендации">
      <div className={`card ${analysis.verdict.kind === "improvements_proposed" ? "warn" : "success"}`}>
        <h2>{analysis.verdict.title}</h2>
        <p>{analysis.verdict.summary}</p>
      </div>

      <div className="cards">
        {recs.map((r) => (
          <div key={r.step_id} className={`card${r.technology === "none" ? " quiet" : ""}`}>
            <div className="row between">
              <b>{r.step_id} · {names[r.step_id]}</b>
              <span className="tag">{TECH[r.technology] ?? r.technology}</span>
            </div>
            {r.problem && <p>{r.problem}</p>}
            <p className="muted">
              Активное время: {fmt(r.active_before_min)} → {fmt(r.active_after_min)} мин
              {r.waiting_after_assumption_min != null && ` · ожидание после допущения: ${fmt(r.waiting_after_assumption_min)} мин`}
            </p>
            {r.human_control && <p><b>Контроль человека:</b> {r.human_control}</p>}
            {r.risks_and_limits && <details><summary>Риски и ограничения</summary><p className="muted">{r.risks_and_limits}</p></details>}
          </div>
        ))}
      </div>

      <div className="card">
        <h2>Ожидаемый эффект (валовый)</h2>
        <p>
          Экономия {fmt(e.active_saved_min)} мин на заявку ({fmt(e.active_reduction_percent)}%),
          {" "}{fmt(e.monthly_labor_hours_saved)} ч и {rub(e.monthly_labor_saving_rub)} в месяц.
        </p>
        <p className="muted">{e.note}</p>
      </div>
      <details className="card"><summary>KPI As-Is</summary><KpiGrid kpi={analysis.kpis_as_is} /></details>

      {error && <ErrorBox text={error} />}
      <div className="row">
        <button disabled={busy || changed.length === 0} onClick={build}>
          {busy ? "Формируем…" : "Сформировать сценарий To-Be"}
        </button>
        {changed.length === 0 && <span className="muted">Изменений не предлагается — сценарий не нужен.</span>}
      </div>
    </Layout>
  );
}
