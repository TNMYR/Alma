import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { generateToBe } from "../api";
import { ErrorBox, KpiGrid, Layout, fmt, rub } from "../components";
import type { AnalysisResult, ProcessModel, ToBeModel } from "../types";
import RecommendationCard from "../widgets/RecommendationCard";

export default function Recommendations({
  process, analysis, onToBeCreated,
}: { process: ProcessModel; analysis: AnalysisResult; onToBeCreated: (t: ToBeModel) => void }) {
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const stepById = Object.fromEntries(process.steps.map((s) => [s.step_id, s]));
  const recs = analysis.recommendations.recommendations;
  const e = analysis.effect;
  const changed = recs.filter((r) => r.technology !== "none" && r.technology !== "manual");
  const nothingToChange = changed.length === 0;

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
        {nothingToChange && (
          <p className="muted">
            Изменений не предлагается — это допустимый результат. Можно продолжить: сценарий To-Be
            сохранит исходные параметры, и вы увидите, что показатели As-Is и To-Be совпадают.
          </p>
        )}
      </div>

      <div className="cards single">
        {recs.map((r) => (
          <RecommendationCard key={r.step_id} rec={r} step={stepById[r.step_id]} />
        ))}
      </div>

      <div className="card">
        <h2>Ожидаемый эффект (валовый, гипотеза)</h2>
        <p>
          Экономия {fmt(e.active_saved_min)} мин на заявку ({fmt(e.active_reduction_percent)}%),
          {" "}{fmt(e.monthly_labor_hours_saved)} ч и {rub(e.monthly_labor_saving_rub)} в месяц.
        </p>
        <p className="muted">{e.note}</p>
      </div>
      <details className="card"><summary>KPI As-Is</summary><KpiGrid kpi={analysis.kpis_as_is} /></details>

      {error && <ErrorBox text={error} />}
      <div className="row">
        <button disabled={busy} onClick={build}>
          {busy ? "Формируем…" : nothingToChange ? "Продолжить без изменений" : "Сформировать сценарий To-Be"}
        </button>
      </div>
    </Layout>
  );
}
