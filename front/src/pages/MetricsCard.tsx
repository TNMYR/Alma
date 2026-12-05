// components/ComparisonChart.tsx
import { BarChart, Bar, XAxis, YAxis, Tooltip, Legend } from "recharts";
import type { EffectResult } from "../types";

export default function ComparisonChart({ result }: { result: EffectResult }) {
    const data = [
        { name: "Работа", asis: result.as_is.active_minutes, tobe: result.to_be.active_minutes },
        { name: "Ожидание", asis: result.as_is.waiting_minutes, tobe: result.to_be.waiting_minutes },
        { name: "Цикл", asis: result.as_is.cycle_minutes, tobe: result.to_be.cycle_minutes },
    ];
    return (
        <BarChart width={600} height={300} data={data}>
            <XAxis dataKey="name" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Bar dataKey="asis" fill="#8884d8" name="As-Is" />
            <Bar dataKey="tobe" fill="#82ca9d" name="To-Be" />
        </BarChart>
    );
}