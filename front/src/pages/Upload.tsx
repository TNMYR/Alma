import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { validateProcess } from "../api";
import { ErrorBox, Layout } from "../components";
import { SAMPLE } from "../sample";
import { checkProcessNumbers } from "../scenario";
import type { ProcessModel } from "../types";

export default function Upload({ onLoaded }: { onLoaded: (p: ProcessModel) => void }) {
  const nav = useNavigate();
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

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
    <Layout current="/" title="Загрузите процесс As-Is">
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
        </div>
      </div>
      {error && <ErrorBox text={error} />}
    </Layout>
  );
}
