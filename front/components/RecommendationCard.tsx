import type { Recommendation } from "../types";

export default function RecommendationCard({ rec }: { rec: Recommendation }) {
    return (
        <div className="card">
            <h3>{rec.step_id}: {rec.problem}</h3>
            <p><b>Технология:</b> {rec.technology}</p>
            <p><b>Признаки:</b> {rec.signals.join("; ")}</p>
            <p><b>Аргументы:</b> {rec.arguments.join("; ")}</p>
            <p><b>Риски:</b> {rec.risks.join("; ")}</p>
            <p><b>Допущения:</b> {rec.assumptions.join("; ")}</p>
            <p><b>Статус эффекта:</b> {rec.effect_status}</p>
        </div>
    );
}