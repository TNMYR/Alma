import { useEffect, useState } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Upload from "./pages/Upload";
import AsIs from "./pages/AsIs";
import Recommendations from "./pages/Recommendations";
import ToBe from "./pages/ToBe";
import ToBePending from "./pages/ToBePending";
import Comparison from "./pages/Comparison";
import { StagesContext } from "./components";
import type { ProcessModel, AnalysisResult, ToBeModel } from "./types";

const STORAGE_KEY = "alma.session.v1";

interface SessionState {
    process: ProcessModel | null;
    analysis: AnalysisResult | null;
    toBe: ToBeModel | null;
    toBeBase: ToBeModel | null;
}

function loadSession(): SessionState {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return { process: null, analysis: null, toBe: null, toBeBase: null };
        const data = JSON.parse(raw) as Partial<SessionState>;
        return {
            process: data.process ?? null,
            analysis: data.analysis ?? null,
            toBe: data.toBe ?? null,
            toBeBase: data.toBeBase ?? null,
        };
    } catch {
        return { process: null, analysis: null, toBe: null, toBeBase: null };
    }
}

export default function App() {
    const initial = loadSession();
    // process — неизменяемый снимок As-Is: ни одна страница его не меняет.
    const [process, setProcess] = useState<ProcessModel | null>(initial.process);
    const [analysis, setAnalysis] = useState<AnalysisResult | null>(initial.analysis);
    const [toBe, setToBe] = useState<ToBeModel | null>(initial.toBe);
    const [toBeBase, setToBeBase] = useState<ToBeModel | null>(initial.toBeBase); // сценарий, как его сформировал backend
    const [draft, setDraft] = useState(false); // выбранный, но ещё не проверенный новый процесс

    // Сохраняем сессию, чтобы вкладки не пропадали после перезагрузки страницы.
    useEffect(() => {
        if (!process) {
            localStorage.removeItem(STORAGE_KEY);
            return;
        }
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify({ process, analysis, toBe, toBeBase }));
        } catch {
            /* хранилище недоступно или переполнено — не мешаем работе */
        }
    }, [process, analysis, toBe, toBeBase]);

    // Пока выбран новый процесс, но не проверен, дальнейшие этапы блокируются.
    const ready = !!process && !draft;
    const reachable = ["/"];
    if (ready) reachable.push("/as-is", "/to-be", "/comparison");
    if (ready && analysis) reachable.push("/recommendations");

    const available = Object.fromEntries(reachable.map((p) => [p, true]));

    return (
        <StagesContext.Provider value={reachable}>
            <BrowserRouter>
                <Routes>
                    <Route
                        path="/"
                        element={
                            <Upload
                                current={process}
                                available={available}
                                onDraft={setDraft}
                                onLoaded={(p) => {
                                    setProcess(p);
                                    setAnalysis(null);
                                    setToBe(null);
                                    setToBeBase(null);
                                }}
                            />
                        }
                    />
                    <Route
                        path="/as-is"
                        element={
                            process ? (
                                <AsIs
                                    process={process}
                                    analysis={analysis}
                                    onAnalyzed={setAnalysis}
                                    available={available}
                                />
                            ) : (
                                <Navigate to="/" />
                            )
                        }
                    />
                    <Route
                        path="/recommendations"
                        element={
                            process && !draft ? (
                                <Recommendations
                                    process={process}
                                    analysis={analysis}
                                    onAnalyzed={setAnalysis}
                                    onToBeCreated={(t) => {
                                        setToBe(t);
                                        setToBeBase(t);
                                    }}
                                    available={available}
                                />
                            ) : (
                                <Navigate to="/" />
                            )
                        }
                    />
                    <Route
                        path="/to-be"
                        element={
                            !process || draft ? (
                                <Navigate to="/" />
                            ) : toBe ? (
                                <ToBe
                                    process={process}
                                    toBe={toBe}
                                    onChange={setToBe}
                                    onReset={() => toBeBase && setToBe(toBeBase)}
                                    available={available}
                                />
                            ) : (
                                <ToBePending
                                    process={process}
                                    analysis={analysis}
                                    onCreate={(t) => {
                                        setToBe(t);
                                        setToBeBase(t);
                                    }}
                                    available={available}
                                />
                            )
                        }
                    />
                    <Route
                        path="/comparison"
                        element={
                            !process || draft ? (
                                <Navigate to="/" />
                            ) : toBe ? (
                                <Comparison process={process} toBe={toBe} available={available} />
                            ) : (
                                <Navigate to="/to-be" />
                            )
                        }
                    />
                    <Route path="*" element={<Navigate to="/" />} />
                </Routes>
            </BrowserRouter>
        </StagesContext.Provider>
    );
}
