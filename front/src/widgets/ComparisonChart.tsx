import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fmt } from "../components";
import type { EffectResult } from "../types";

export default function ComparisonChart({ result }: { result: EffectResult }) {
  const data = [
    { name: "Работа", asis: result.as_is.active_minutes, tobe: result.to_be.active_minutes },
    { name: "Ожидание", asis: result.as_is.waiting_minutes, tobe: result.to_be.waiting_minutes },
    { name: "Цикл", asis: result.as_is.cycle_minutes, tobe: result.to_be.cycle_minutes },
  ];
  return (
    <div style={{ width: "100%", height: 280 }}>
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="#f2e1e3" vertical={false} />
          <XAxis dataKey="name" />
          <YAxis unit=" мин" width={72} />
          <Tooltip formatter={(v) => `${fmt(Number(v))} мин`} />
          <Legend />
          <Bar dataKey="asis" fill="#d9a3ab" name="As-Is" radius={[4, 4, 0, 0]} />
          <Bar dataKey="tobe" fill="#a91f32" name="To-Be" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
