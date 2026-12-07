import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { generateToBe } from "../api";
import { ErrorBox, Layout, Loading } from "../components";
import type { StageAvailability } from "../components";
import type { AnalysisResult, ProcessModel, ToBeModel } from "../types";

/**
 * Пока сценария To-Be нет, повторяем логику кнопки «Сформировать сценарий To-Be»
 * с вкладки «Рекомендации»: как только сценарий готов — открываем его.
 */
export default function ToBePending({
  process, analysis, onCreate, available,
}: {
  process: ProcessModel;
  analysis: AnalysisResult | null;
  onCreate: (t: ToBeModel) => void;
  available?: StageAvailability;
}) {
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function build() {
    setBusy(true);
    setError("");
    try {
      onCreate(await generateToBe(process));
      nav("/to-be", { replace: true });
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  // Автоматически собираем сценарий, как это делает кнопка, как только анализ готов.
  useEffect(() => {
    if (!analysis) return;
    const changed = analysis.recommendations.recommendations.filter(
      (r) => r.technology !== "none" && r.technology !== "manual",
    );
    if (changed.length === 0) return;
    let alive = true;
    setBusy(true);
    generateToBe(process)
      .then((t) => {
        if (!alive) return;
        onCreate(t);
        nav("/to-be", { replace: true });
      })
      .catch((e) => {
        if (!alive) return;
        setError((e as Error).message);
        setBusy(false);
      });
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [process, analysis]);

  const noChanges = !!analysis && analysis.recommendations.recommendations.every(
    (r) => r.technology === "none" || r.technology === "manual",
  );

  return (
    <Layout current="/to-be" title="Сценарий To-Be" available={available}>
      <p className="muted lead">Сценарий ещё не сформирован — строим его по рекомендациям, как по кнопке «Сформировать сценарий To-Be».</p>
      {noChanges
        ? !error && (
            <div className="card success">
              Рекомендации не меняют время этапов: сценарий To-Be совпадёт с As-Is.
              Можно продолжить — пустой сценарий и сравнение покажут, что показатели те же.
            </div>
          )
        : !error && <Loading text="Формируем сценарий To-Be" />}
      {error && <ErrorBox text={error} />}
      {(error || noChanges) && (
        <div className="row">
          <button disabled={busy} onClick={build}>
            {busy ? "Формируем…" : noChanges ? "Сформировать сценарий" : "Попробовать снова"}
          </button>
          <button className="ghost" onClick={() => nav("/recommendations")}>К рекомендациям</button>
        </div>
      )}
    </Layout>
  );
}
