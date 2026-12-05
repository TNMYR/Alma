// components/ScenarioEditor.tsx
import type { ProcessModel, StepOverride, ToBeModel } from "../types";

const num = (v: string): number | undefined =>
    v.trim() === "" || isNaN(Number(v)) ? undefined : Math.max(0, Number(v));

export default function ScenarioEditor({
    process,
    toBe,
    onChange,
}: {
    process: ProcessModel;
    toBe: ToBeModel;
    onChange: (t: ToBeModel) => void;
}) {
    function patch(stepId: string, p: Partial<StepOverride>) {
        const exists = toBe.step_overrides.find((o) => o.step_id === stepId);
        const step_overrides: StepOverride[] = exists
            ? toBe.step_overrides.map((o) => (o.step_id === stepId ? { ...o, ...p } : o))
            : [
                ...toBe.step_overrides,
                {
                    step_id: stepId,
                    technology: "none",
                    rationale: "",
                    ...p,
                },
            ];
        onChange({ ...toBe, step_overrides });
    }

    return (
        <div className="card">
            {process.steps.map((s) => {
                const o = toBe.step_overrides.find((x) => x.step_id === s.step_id);
                const processing = o?.processing_min ?? s.processing_min;
                const waiting = o?.waiting_min ?? s.waiting_min;
                const processingChanged = processing !== s.processing_min;
                const waitingChanged = waiting !== s.waiting_min;

                return (
                    <div key={s.step_id} className="scenario-step">
                        <b>
                            {s.step_id} · {s.name}
                        </b>
                        <div className="row wrap">
                            <label>
                                Технология
                                <select
                                    value={o?.technology ?? "none"}
                                    onChange={(e) => patch(s.step_id, { technology: e.target.value })}
                                >
                                    <option value="none">Без изменений</option>
                                    <option value="manual">Вручную</option>
                                    <option value="rules_api">Правила / API</option>
                                    <option value="rpa">RPA</option>
                                    <option value="template_automation">Шаблоны и рассылки</option>
                                    <option value="classic_ml">Классический ML</option>
                                    <option value="ocr_llm_human_review">OCR + LLM + проверка человеком</option>
                                    <option value="llm_assistant">LLM-ассистент</option>
                                </select>
                            </label>

                            <label>
                                Работа, мин <span className="muted">(было {s.processing_min})</span>
                                <input
                                    type="number"
                                    min={0}
                                    step="0.5"
                                    value={o?.processing_min ?? ""}
                                    placeholder={String(s.processing_min)}
                                    onChange={(e) => patch(s.step_id, { processing_min: num(e.target.value) })}
                                />
                            </label>

                            <label>
                                Ожидание, мин <span className="muted">(было {s.waiting_min})</span>
                                <input
                                    type="number"
                                    min={0}
                                    step="0.5"
                                    value={o?.waiting_min ?? ""}
                                    placeholder={String(s.waiting_min)}
                                    onChange={(e) => patch(s.step_id, { waiting_min: num(e.target.value) })}
                                />
                            </label>
                        </div>

                        <label>
                            Обоснование
                            <textarea
                                rows={2}
                                value={o?.rationale ?? ""}
                                onChange={(e) => patch(s.step_id, { rationale: e.target.value })}
                            />
                        </label>

                        {processingChanged && (
                            <label>
                                Допущение по активному времени <span className="muted">(обязательно)</span>
                                <input
                                    type="text"
                                    value={o?.processing_assumption ?? ""}
                                    onChange={(e) => patch(s.step_id, { processing_assumption: e.target.value })}
                                    placeholder="Почему изменилось время работы"
                                />
                            </label>
                        )}

                        {waitingChanged && (
                            <label>
                                Допущение по ожиданию <span className="muted">(обязательно)</span>
                                <input
                                    type="text"
                                    value={o?.waiting_assumption ?? ""}
                                    onChange={(e) => patch(s.step_id, { waiting_assumption: e.target.value })}
                                    placeholder="Почему изменилось время ожидания"
                                />
                            </label>
                        )}

                        {o?.human_control && (
                            <p className="muted">Контроль человека: {o.human_control}</p>
                        )}
                    </div>
                );
            })}
        </div>
    );
}