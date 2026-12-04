import type { Kpi } from "../types";

export default function MetricsCard({ kpi, title }: { kpi: Kpi; title: string }) {
    return (
        <div className="card">
            <h3>{title}</h3>
            <ul>
                <li>Активная работа: {kpi.active_minutes.toFixed(1)} мин</li>
                <li>Ожидание: {kpi.waiting_minutes.toFixed(1)} мин</li>
                <li>Цикл: {kpi.cycle_minutes.toFixed(1)} мин</li>
                <li>Трудозатраты: {kpi.labor_hours.toFixed(2)} ч/мес</li>
                <li>Стоимость: {kpi.labor_cost_rub.toLocaleString("ru-RU")} ₽/мес</li>
            </ul>
        </div>
    );
}