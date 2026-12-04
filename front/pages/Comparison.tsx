// pages/Comparison.tsx
import { useEffect, useState } from "react";
import MetricsCard from "../components/MetricsCard";
import ComparisonChart from "../components/ComparisonChart";
import { api } from "../services/api";
import type { ProcessModel, ToBeModel, ComparisonResult } from "../types";

export default function Comparison({ process, toBe }: { process: ProcessModel; toBe: ToBeModel }) {
    const [result, setResult] = useState<ComparisonResult | null>(null);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        api.compare(process, toBe).then(setResult).catch((e) => setError(String(e)));
    }, [process, toBe]);

    if (error) return <pre className="error">{error}</pre>;
    if (!result) return <p>Расчёт...</p>;

    return (
        <div className="page">
            <h1>Сравнение</h1>
            <div className="cards">
                <MetricsCard kpi={result.kpi_as_is} title="As-Is" />
                <MetricsCard kpi={result.kpi_to_be} title="To-Be" />
            </div>
            <p>Экономия активной работы: {result.active_saving_min_per_case} мин/заявку</p>
            <p>Валовая экономия: {result.gross_saving_rub.toLocaleString("ru-RU")} ₽/мес</p>
            <ComparisonChart result={result} />
        </div>
    );
}