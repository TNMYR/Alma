// pages/ToBe.tsx
import { useNavigate } from "react-router-dom";
import ScenarioEditor from "../components/ScenarioEditor";
import type { ProcessModel, ToBeModel } from "../types";

export default function ToBe({
    process,
    toBe,
    onChange,
}: {
    process: ProcessModel;
    toBe: ToBeModel;
    onChange: (t: ToBeModel) => void;
}) {
    const navigate = useNavigate();
    return (
        <div className="page">
            <h1>To-Be</h1>
            <ScenarioEditor process={process} toBe={toBe} onChange={onChange} />
            <button onClick={() => navigate("/comparison")}>Сравнить As-Is / To-Be</button>
        </div>
    );
}