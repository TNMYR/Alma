import { useNavigate } from "react-router-dom";
import RecommendationCard from "../components/RecommendationCard";
import type { ProcessModel, AnalysisResult, ToBeModel } from "../types";

export default function Recommendations({
    process,
    analysis,
    onToBeCreated,
}: {
    process: ProcessModel;
    analysis: AnalysisResult;
    onToBeCreated: (t: ToBeModel) => void;
}) {
    const navigate = useNavigate();

    function buildToBe() {
        const overrides = analysis.problems
            .filter((r) => r.technology !== "none" && r.technology !== "manual")
            .map((r) => ({ step_id: r.step_id, technology: r.technology }));
        const toBe: ToBeModel = { process_id: process.process_id, overrides };
        onToBeCreated(toBe);
        navigate("/to-be");
    }

    return (
        <div className="page">
            <h1>Рекомендации</h1>
            {analysis.no_changes_needed ? (
                <div className="card success">
                    <h2>Существенных улучшений не требуется</h2>
                    <p>{analysis.no_changes_reason}</p>
                </div>
            ) : (
                analysis.problems.map((r) => <RecommendationCard key={r.step_id} rec={r} />)
            )}
            <button onClick={buildToBe}>Сформировать To-Be</button>
        </div>
    );
}