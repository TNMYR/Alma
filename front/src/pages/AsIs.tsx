import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { analyzeProcess } from "../api";
import { ErrorBox, KpiGrid, Layout, Loading, Tape } from "../components";
import type { StageAvailability } from "../components";
import type { AnalysisResult, ProcessModel } from "../types";
import ProcessGraph from "../widgets/ProcessGraph";

export default function AsIs({
  process,
  analysis,
  onAnalyzed,
  available,
}: {
  process: ProcessModel;
  analysis: AnalysisResult | null;
  onAnalyzed: (a: AnalysisResult) => void;
  available?: StageAvailability;
}) {
  const nav = useNavigate();
  const [error, setError] = useState("");

  useEffect(() => {
    if (analysis) return;
    let alive = true;
    setError("");
    analyzeProcess(process)
      .then((a) => alive && onAnalyzed(a))
      .catch((e) => alive && setError(e.message));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [process, analysis]);

  const data = analysis;
  const problems = data?.problems.problems ?? [];
  const flagged = new Set(problems.map((p) => p.step_id));

  return (
    <Layout current="/as-is" title={process.name} available={available}>
      <p className="muted lead">
        {process.monthly_volume.toLocaleString("ru-RU")} заявок в месяц · {process.hourly_cost_rub} ₽/час
      </p>
      {error && <ErrorBox text={error} />}
      {!data && !error && <Loading text="Анализируем процесс" />}
      {data && (
        <>
          <KpiGrid kpi={data.kpis_as_is} />
          <div className="card">
            <h2>Схема процесса As-Is</h2>
            <p className="muted">Этапы и связи между ними. Подсвечены этапы с найденными проблемами.</p>
            <ProcessGraph steps={process.steps} flagged={flagged} />
          </div>
          <div className="card">
            <h2>Время по этапам</h2>
            <Tape steps={process.steps} flagged={flagged} />
          </div>
          <div className={`card ${problems.length ? "warn" : "success"}`}>
            <h2>{data.verdict.title}</h2>
            <p>{data.verdict.summary}</p>
          </div>
          {problems.length > 0 && <h2>Проблемные этапы</h2>}
          {problems.map((p) => (
            <div key={p.step_id} className="card">
              <div className="row between">
                <b>{p.step_id} · {p.step_name}</b>
                <span className={`tag ${p.significance}`}>значимость: {p.significance}</span>
              </div>
              <p>{p.problem}</p>
              {p.discouraged && <p className="muted">Автоматизация не рекомендуется: {p.reason}</p>}
              <details><summary>Основания</summary><p className="muted">{p.evidence}</p></details>
            </div>
          ))}
          <details className="card">
            <summary>Ограничения модели</summary>
            <ul>{data.limitations.map((l) => <li key={l}>{l}</li>)}</ul>
          </details>
          <div className="row">
            <button onClick={() => nav("/recommendations")}>Перейти к рекомендациям</button>
          </div>
        </>
      )}
    </Layout>
  );
}
