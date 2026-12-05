import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import ProcessGraph from "../components/ProcessGraph";
import MetricsCard from "../components/MetricsCard";
import { api } from "../services/api";
import type { ProcessModel, AnalysisResult, Kpi } from "../types";

function computeKpi(p: ProcessModel): Kpi {
    const active = p.steps.reduce((s, x) => s + x.processing_min, 0);
    const waiting = p.steps.reduce((s, x) => s + x.waiting_min, 0);
    const cycle = active + waiting;
    const labor_hours = (p.monthly_volume * active) / 60;
    return {
        active_minutes: active,
        waiting_minutes: waiting,
        cycle_minutes: cycle,
        labor_hours,
        labor_cost_rub: labor_hours * p.hourly_cost_rub,
    };
}

export default function AsIs({
    process,
    onAnalyzed,
}: {
    process: ProcessModel;
    onAnalyzed: (a: AnalysisResult) => void;
}) {
    const kpi = useMemo(() => computeKpi(process), [process]);
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    async function runAnalysis() {
        setLoading(true);
        try {
            const res = await api.analyze(process);
            onAnalyzed(res);
            navigate("/recommendations");
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="page">
            <h1>As-Is: {process.name}</h1>
            <MetricsCard kpi={kpi} title="As-Is" />
            <ProcessGraph process={process} />
            <button onClick={runAnalysis} disabled={loading}>
                {loading ? "Анализ..." : "Запустить анализ"}
            </button>
        </div>
    );
}