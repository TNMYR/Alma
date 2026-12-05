import { useEffect, useState } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Upload from "./pages/Upload";
import AsIs from "./pages/AsIs";
import Recommendations from "./pages/Recommendations";
import ToBe from "./pages/ToBe";
import ToBePending from "./pages/ToBePending";
import Comparison from "./pages/Comparison";
import type { ProcessModel, AnalysisResult, ToBeModel } from "./types";

const STORAGE_KEY = "alma.session.v1";

interface SessionState {
    process: ProcessModel | null;
    analysis: AnalysisResult | null;
    toBe: ToBeModel | null;
}

function loadSession(): SessionState {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return { process: null, analysis: null, toBe: null };
        const data = JSON.parse(raw) as Partial<SessionState>;
        return {
            process: data.process ?? null,
            analysis: data.analysis ?? null,
            toBe: data.toBe ?? null,
        };
    } catch {
        return { process: null, analysis: null, toBe: null };
    }
}

/** Какие этапы можно открыть с текущими данными. Сценарий To-Be достраивается автоматически при переходе. */
function availability(process: ProcessModel | null, analysis: AnalysisResult | null, draft: boolean) {
    if (draft) {
        return {
            "/": true,
            "/as-is": false,
            "/recommendations": false,
            "/to-be": false,
            "/comparison": false,
        };
    }
    return {
        "/": true,
        "/as-is": !!process,
        "/recommendations": !!process && !!analysis,
        "/to-be": !!process,
        "/comparison": !!process,
    };
}

export default function App() {
    const initial = loadSession();
    const [process, setProcess] = useState<ProcessModel | null>(initial.process);
    const [analysis, setAnalysis] = useState<AnalysisResult | null>(initial.analysis);
    const [toBe, setToBe] = useState<ToBeModel | null>(initial.toBe);
    const [draft, setDraft] = useState(false);

    useEffect(() => {
        if (!process) {
            localStorage.removeItem(STORAGE_KEY);
            return;
        }
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify({ process, analysis, toBe }));
        } catch {
            /* хранилище недоступно или переполнено — не мешаем работе */
        }
    }, [process, analysis, toBe]);

    const available = availability(process, analysis, draft);

    return (
        <BrowserRouter>
            <Routes>
                <Route
                    path="/"
                    element={
                        <Upload
                            onDraft={setDraft}
                            current={process}
                            available={available}
                            onLoaded={(p) => {
                                setProcess(p);
                                setAnalysis(null);
                                setToBe(null);
                            }}
                        />
                    }
                />
                <Route
                    path="/as-is"
                    element={
                        process ? (
                            <AsIs process={process} analysis={analysis} onAnalyzed={setAnalysis} available={available} />
                        ) : (
                            <Navigate to="/" replace />
                        )
                    }
                />
                <Route
                    path="/recommendations"
                    element={
                        process ? (
                            <Recommendations
                                process={process}
                                analysis={analysis}
                                onAnalyzed={setAnalysis}
                                onToBeCreated={setToBe}
                                available={available}
                            />
                        ) : (
                            <Navigate to="/" replace />
                        )
                    }
                />
                <Route
                    path="/to-be"
                    element={
                        !process ? (
                            <Navigate to="/" replace />
                        ) : toBe ? (
                            <ToBe
                                process={process}
                                toBe={toBe}
                                onChange={setToBe}
                                onReset={() => setToBe(null)}
                                available={available}
                            />
                        ) : (
                            <ToBePending
                                process={process}
                                analysis={analysis}
                                onCreate={setToBe}
                                available={available}
                            />
                        )
                    }
                />
                <Route
                    path="/comparison"
                    element={
                        !process ? (
                            <Navigate to="/" replace />
                        ) : toBe ? (
                            <Comparison process={process} toBe={toBe} available={available} />
                        ) : (
                            <Navigate to="/to-be" replace />
                        )
                    }
                />
                <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
        </BrowserRouter>
    );
}
