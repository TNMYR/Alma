import { POLICY, TECH, fmt } from "../components";
import type { Recommendation, StepModel } from "../types";

const list = (v: unknown): string[] =>
  Array.isArray(v) ? v.map(String).filter(Boolean) : typeof v === "string" && v.trim() ? [v] : [];

function Block({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <div className="rec-block">
      <h4>{title}</h4>
      <ul>{items.map((t, i) => <li key={i}>{t}</li>)}</ul>
    </div>
  );
}

function humanControl(rec: Recommendation, step?: StepModel): string {
  if (rec.human_control) return rec.human_control;
  if (step?.automation_policy === "human_review") return "обязательна проверка человеком (политика human_review)";
  if (step?.automation_policy === "manual_only") return "этап выполняет человек (политика manual_only)";
  return "не требуется";
}

export default function RecommendationCard({ rec, step }: { rec: Recommendation; step?: StepModel }) {
  const unchanged = rec.technology === "none" || rec.technology === "manual";
  const evidence = (
    <>
      <Block title="Признаки проблемы" items={list(rec.signals)} />
      <Block title="Аргументы выбора технологии" items={list(rec.arguments)} />
      <Block title="Риски" items={list(rec.risks)} />
      <Block title="Ограничения" items={list(rec.risks_and_limits)} />
      <Block title="Допущения" items={list(rec.assumptions)} />
    </>
  );
  return (
    <div className={`card${rec.technology === "none" ? " quiet" : ""}`}>
      <div className="row between">
        <b>{rec.step_id} · {step?.name}</b>
        <span className="tag">{TECH[rec.technology] ?? rec.technology}</span>
      </div>
      {step && <p className="muted">{step.role} · политика: {POLICY[step.automation_policy] ?? step.automation_policy}</p>}
      <p><b>Найденная проблема:</b> {rec.problem || "значимых проблем не найдено"}</p>
      <p className="muted">
        Активное время: {fmt(rec.active_before_min)} → {fmt(rec.active_after_min)} мин
        {rec.waiting_after_assumption_min != null && ` · ожидание после допущения: ${fmt(rec.waiting_after_assumption_min)} мин`}
      </p>
      <p><b>Контроль человеком:</b> {humanControl(rec, step)}</p>
      {unchanged
        ? <details><summary>Почему так</summary>{evidence}</details>
        : <details open><summary>Обоснование рекомендации</summary>{evidence}</details>}
      {rec.effect_status && <p className="muted">Статус эффекта: {rec.effect_status}. Эффект — гипотеза, не подтверждённый результат.</p>}
    </div>
  );
}
