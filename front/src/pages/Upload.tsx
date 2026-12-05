import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { validateProcess } from "../api";
import { ErrorBox, Layout } from "../components";
import type { StageAvailability } from "../components";
import { SAMPLE } from "../sample";
import { checkProcessNumbers } from "../scenario";
import type { ProcessModel } from "../types";

export default function Upload({
  onLoaded,
  current,
  available,
  onDraft,
}: {
  onLoaded: (p: ProcessModel) => void;
  current?: ProcessModel | null;
  available?: StageAvailability;
  onDraft?: (active: boolean) => void;
}) {
  const nav = useNavigate();
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [replacing, setReplacing] = useState(false);

  // Черновик (выбранный файл или введённый текст) блокирует этапы, пока его не проверят.
  const showForm = !current || replacing;
  // Пока идёт «Загрузить другой процесс», этап «Процесс» остаётся рабочим, остальные блокируются.
  const hasDraft = replacing || (showForm && text.trim() !== "");

  // Поднимаем состояние черновика и сбрасываем его при уходе со вкладки.
  useEffect(() => {
    onDraft?.(hasDraft);
    return () => onDraft?.(false);
  }, [hasDraft, onDraft]);

  async function submit(raw: string) {
    setError("");
    let parsed: unknown;
    try {
      parsed = JSON.parse(raw);
    } catch {
      setError("Это не JSON. Проверьте запятые и кавычки.");
      return;
    }
    const local = checkProcessNumbers(parsed);
    if (local.length) {
      setError(local.join("\n"));
      return;
    }
    setBusy(true);
    try {
      const res = await validateProcess(parsed);
      if (!res.ok) return setError(res.errors.join("\n"));
      setText("");
      setReplacing(false);
      onLoaded(parsed as ProcessModel);
      nav("/as-is");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onFile(f?: File) {
    if (f) setText(await f.text());
  }

  return (
    <Layout current="/" title={current && !replacing ? current.name : "Загрузите процесс As-Is"} available={available}>
      {current && !replacing && (
        <>
          <p className="muted lead">
            {current.monthly_volume.toLocaleString("ru-RU")} заявок в месяц · {current.hourly_cost_rub} ₽/час · {current.steps.length} этапов
          </p>
          <div className="card table-wrap">
            <table>
              <thead><tr><th>#</th><th>Этап</th><th>Роль</th><th>Работа, мин</th><th>Ожидание, мин</th><th>Политика</th></tr></thead>
              <tbody>
                {current.steps.map((s) => (
                  <tr key={s.step_id}>
                    <td>{s.step_id}</td>
                    <td>{s.name}</td>
                    <td>{s.role}</td>
                    <td>{s.processing_min}</td>
                    <td>{s.waiting_min}</td>
                    <td>{s.automation_policy}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="row">
            <button onClick={() => nav("/as-is")}>Перейти к анализу</button>
            <button className="ghost" onClick={() => { setReplacing(true); setText(""); setError(""); }}>
              Загрузить другой процесс
            </button>
          </div>
        </>
      )}

      {!showForm ? null : (
        <>
          <p className="muted lead">
            Опишите текущий процесс в JSON: этапы, время обработки, ожидание, политику автоматизации.
            Этапы должны идти по цепочке — каждый ведёт к следующему.
          </p>
          <div className="card">
            <div className="row">
              <input type="file" accept=".json,application/json" onChange={(e) => onFile(e.target.files?.[0])} />
              <button className="ghost" onClick={() => setText(JSON.stringify(SAMPLE, null, 2))}>Вставить демо-пример</button>
            </div>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder='{"process_id": "P001", "name": "...", "steps": [...]}'
              rows={16}
              spellCheck={false}
              aria-label="JSON процесса"
            />
            <div className="row">
              <button disabled={!text.trim() || busy} onClick={() => submit(text)}>
                {busy ? "Проверяем…" : "Проверить и проанализировать"}
              </button>
              {replacing && (
                <button className="ghost" onClick={() => { setReplacing(false); setError(""); }}>Отмена</button>
              )}
            </div>
          </div>
          {error && <ErrorBox text={error} />}
        </>
      )}
    </Layout>
  );
}
