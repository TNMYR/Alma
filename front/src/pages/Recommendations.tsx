import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";



import { analyzeProcess, generateToBe } from "../api";
import { ErrorBox, KpiGrid, Layout, Loading, TECH, fmt, rub } from "../components";
import type { StageAvailability } from "../components";

import type { AnalysisResult, ProcessModel, ToBeModel } from "../types";
import RecommendationCard from "../widgets/RecommendationCard";

export default function Recommendations({
  process, analysis, onAnalyzed, onToBeCreated, available,
}: {
  process: ProcessModel;
  analysis: AnalysisResult | null;
  onAnalyzed: (a: AnalysisResult) => void;
  onToBeCreated: (t: ToBeModel) => void;
  available?: StageAvailability;
}) {
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const [loadError, setLoadError] = useState("");

  // Если анализ не пришёл из предыдущего шага (например, страницу перезагрузили) — запрашиваем его здесь.
  useEffect(() => {
    if (analysis) return;
    let alive = true;
    setLoadError("");
    analyzeProcess(process)
      .then((a) => alive && onAnalyzed(a))
      .catch((e) => alive && setLoadError(e.message));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [process, analysis]);

  const names = Object.fromEntries(process.steps.map((s) => [s.step_id, s.name]));
  const stepById = Object.fromEntries(process.steps.map((s) => [s.step_id, s]));
  const recs = analysis?.recommendations.recommendations ?? [];
  const e = analysis?.effect;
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

  if (!analysis) {
    return (
      <Layout current="/recommendations" title="Рекомендации" available={available}>
        {loadError ? <ErrorBox text={loadError} /> : <Loading text="Готовим рекомендации" />}
      </Layout>
    );
  }

  return (
    <Layout current="/recommendations" title="Рекомендации" available={available}>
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
        {e ? (
          <>
            <p>
              Экономия {fmt(e.active_saved_min)} мин на заявку ({fmt(e.active_reduction_percent)}%),
              {" "}{fmt(e.monthly_labor_hours_saved)} ч и {rub(e.monthly_labor_saving_rub)} в месяц.
            </p>
            <p className="muted">{e.note}</p>
          </>
        ) : (
          <p className="muted">Оценка эффекта недоступна.</p>
        )}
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
