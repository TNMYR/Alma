import type { Recommendation } from "../types";

function joinOrDash(arr?: string[] | null): string {
    return arr && arr.length > 0 ? arr.join("; ") : "—";
}

export default function RecommendationCard({ rec }: { rec: Recommendation }) {
    return (
        <div className="card">
            <h3>
                {rec.step_id}: {rec.problem ?? "Проблема не указана"}
            </h3>

            <p>
                <b>Технология:</b> {rec.technology}
            </p>

            <p>
                <b>Признаки:</b> {joinOrDash(rec.signals)}
            </p>

            <p>
                <b>Аргументы:</b> {joinOrDash(rec.arguments)}
            </p>

            <p>
                <b>Риски:</b> {joinOrDash(rec.risks)}
            </p>

            <p>
                <b>Допущения:</b> {joinOrDash(rec.assumptions)}
            </p>

            {rec.risks_and_limits && (
                <p>
                    <b>Ограничения:</b> {rec.risks_and_limits}
                </p>
            )}

            {rec.human_control && (
                <p>
                    <b>Контроль человека:</b> {rec.human_control}
                </p>
            )}

            <p>
                <b>Активное время:</b> {rec.active_before_min} → {rec.active_after_min} мин
                {rec.waiting_after_assumption_min != null &&
                    ` · ожидание после допущения: ${rec.waiting_after_assumption_min} мин`}
            </p>

            <p>
                <b>Статус эффекта:</b> {rec.effect_status}
            </p>
        </div>
    );
}