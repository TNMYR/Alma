// components/ScenarioEditor.tsx
import type { ProcessModel, ToBeModel } from "../types";

export default function ScenarioEditor({
    process,
    toBe,
    onChange,
}: {
    process: ProcessModel;
    toBe: ToBeModel;
    onChange: (t: ToBeModel) => void;
}) {
    function update(stepId: string, patch: Partial<{ processing_min: number; waiting_min: number }>) {
        const exists = toBe.overrides.find((o) => o.step_id === stepId);
        const overrides = exists
            ? toBe.overrides.map((o) => (o.step_id === stepId ? { ...o, ...patch } : o))
            : [...toBe.overrides, { step_id: stepId, ...patch }];
        onChange({ ...toBe, overrides });
    }

    return (
        <div className="card">
            {process.steps.map((s) => {
                const o = toBe.overrides.find((x) => x.step_id === s.step_id);
                return (
                    <div key={s.step_id} className="row">
                        <span>{s.name}</span>
                        <label>
                            работа:
                            <input
                                type="number"
                                value={o?.processing_min ?? s.processing_min}
                                onChange={(e) => update(s.step_id, { processing_min: Number(e.target.value) })}
                            />
                        </label>
                        <label>
                            ожидание:
                            <input
                                type="number"
                                value={o?.waiting_min ?? s.waiting_min}
                                onChange={(e) => update(s.step_id, { waiting_min: Number(e.target.value) })}
                            />
                        </label>
                    </div>
                );
            })}
        </div>
    );
}