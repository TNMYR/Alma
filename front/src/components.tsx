import { createContext, useContext, type ReactNode } from "react";
import { Link } from "react-router-dom";
import type { Kpi, StepModel } from "./types";

export const fmt = (n: number | null | undefined, digits = 1) =>
  n == null ? "—" : n.toLocaleString("ru-RU", { maximumFractionDigits: digits });
export const rub = (n: number) => `${fmt(n, 0)} ₽`;

export const TECH: Record<string, string> = {
  manual: "Вручную",
  none: "Без изменений",
  rules_api: "Правила / API",
  rpa: "RPA",
  template_automation: "Шаблоны и рассылки",
  classic_ml: "Классический ML",
  ocr_llm_human_review: "OCR + LLM + проверка человеком",
  llm_assistant: "LLM-ассистент",
};

export const POLICY: Record<string, string> = {
  allow: "автоматизация допустима",
  human_review: "только с проверкой человеком",
  manual_only: "только вручную",
};

const STAGES = [
  ["/", "Процесс"],
  ["/as-is", "Анализ As-Is"],
  ["/recommendations", "Рекомендации"],
  ["/to-be", "Сценарий To-Be"],
  ["/comparison", "Сравнение"],
];

/** Какие вкладки доступны сейчас (задаётся в App по наличию данных). */
export const StagesContext = createContext<string[]>(["/"]);

/** Явная карта доступности этапа: доступен, если `available[path] !== false`. */
export type StageAvailability = Record<string, boolean>;

export function Layout({
  current,
  title,
  available,
  children,
}: {
  current: string;
  title: string;
  available?: StageAvailability;
  children: ReactNode;
}) {
  const idx = STAGES.findIndex(([p]) => p === current);
  const reachable = useContext(StagesContext);
  return (
    <div className="page">
      <nav className="stages" aria-label="Этапы работы">
        {STAGES.map(([path, label], i) => {
          if (i === idx)
            return <span key={path} className="stage current" aria-current="step">{label}</span>;
          const enabled = available ? available[path] !== false : reachable.includes(path);
          if (enabled)
            return <Link key={path} to={path} className={i < idx ? "stage done" : "stage open"}>{label}</Link>;
          return (
            <span key={path} className="stage locked" aria-disabled="true" title="Сначала завершите предыдущие этапы">
              {label}
            </span>
          );
        })}
      </nav>
      <h1>{title}</h1>
      {children}
    </div>
  );
}

export function Loading({ text }: { text: string }) {
  return <p className="muted">{text}…</p>;
}

export function ErrorBox({ text }: { text: string }) {
  return <div className="card error" role="alert">{text}</div>;
}

export function KpiGrid({ kpi }: { kpi: Kpi }) {
  const items: [string, string][] = [
    ["Активное время", `${fmt(kpi.active_minutes)} мин`],
    ["Ожидание", `${fmt(kpi.waiting_minutes)} мин`],
    ["Цикл", `${fmt(kpi.cycle_minutes)} мин`],
    ["Трудозатраты", `${fmt(kpi.monthly_labor_hours)} ч/мес`],
    ["Стоимость труда", `${rub(kpi.monthly_labor_cost_rub)}/мес`],
  ];
  return (
    <div className="kpis">
      {items.map(([l, v]) => (
        <div key={l} className="kpi"><span className="kpi-v">{v}</span><span className="muted">{l}</span></div>
      ))}
    </div>
  );
}

/** Лента процесса: тёмный отрезок — работа, штриховка — ожидание. */
export function Tape({ steps, flagged }: { steps: StepModel[]; flagged?: Set<string> }) {
  const max = Math.max(...steps.map((s) => s.processing_min + s.waiting_min), 1);
  return (
    <div className="tape" role="list">
      {steps.map((s) => (
        <div key={s.step_id} className={`tape-row${flagged?.has(s.step_id) ? " flagged" : ""}`} role="listitem">
          <div className="tape-name"><b>{s.step_id}</b> {s.name}<span className="muted"> · {s.role}</span></div>
          <div className="tape-bar" title={`Работа ${s.processing_min} мин, ожидание ${s.waiting_min} мин`}>
            <i className="work" style={{ width: `${(s.processing_min / max) * 100}%` }} />
            <i className="wait" style={{ width: `${(s.waiting_min / max) * 100}%` }} />
          </div>
          <div className="tape-num">{fmt(s.processing_min)} / {fmt(s.waiting_min)} мин</div>
        </div>
      ))}
      <p className="muted legend"><i className="work" /> работа <i className="wait" /> ожидание</p>
    </div>
  );
}
