import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";
import type { ProcessModel } from "../types";

export default function Upload({ onLoaded }: { onLoaded: (p: ProcessModel) => void }) {
    const [error, setError] = useState<string | null>(null);
    const [preview, setPreview] = useState<ProcessModel | null>(null);
    const navigate = useNavigate();

    async function handleFile(file: File) {
        setError(null);
        try {
            const text = await file.text();
            const parsed = JSON.parse(text) as ProcessModel;
            const res = await api.uploadProcess(parsed);
            if (!res.ok) {
                setError((res.errors ?? ["Неизвестная ошибка"]).join("\n"));
                return;
            }
            setPreview(parsed);
            onLoaded(parsed);
        } catch (e) {
            setError(e instanceof Error ? e.message : "Ошибка чтения файла");
        }
    }

    return (
        <div className="page">
            <h1>Загрузка процесса</h1>
            <input
                type="file"
                accept="application/json"
                onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
            />
            {error && <pre className="error">{error}</pre>}
            {preview && (
                <div className="card">
                    <h2>{preview.name}</h2>
                    <p>{preview.description}</p>
                    <p>Этапов: {preview.steps.length}</p>
                    <button onClick={() => navigate("/as-is")}>Построить As-Is</button>
                </div>
            )}
        </div>
    );
}