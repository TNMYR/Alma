import { useState } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Upload from "./pages/Upload";
import AsIs from "./pages/AsIs";
import Recommendations from "./pages/Recommendations";
import ToBe from "./pages/ToBe";
import Comparison from "./pages/Comparison";
import type { ProcessModel, AnalysisResult, ToBeModel } from "./types";

export default function App() {
    const [process, setProcess] = useState<ProcessModel | null>(null);
    const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
    const [toBe, setToBe] = useState<ToBeModel | null>(null);

    return (
        <BrowserRouter>
            <Routes>
                <Route
                    path="/"
                    element={
                        <Upload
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
                            <AsIs
                                process={process}
                                onAnalyzed={(a) => setAnalysis(a)}
                            />
                        ) : (
                            <Navigate to="/" />
                        )
                    }
                />
                <Route
                    path="/recommendations"
                    element={
                        process && analysis ? (
                            <Recommendations
                                process={process}
                                analysis={analysis}
                                onToBeCreated={(t) => setToBe(t)}
                            />
                        ) : (
                            <Navigate to="/" />
                        )
                    }
                />
                <Route
                    path="/to-be"
                    element={
                        process && toBe ? (
                            <ToBe process={process} toBe={toBe} onChange={setToBe} />
                        ) : (
                            <Navigate to="/" />
                        )
                    }
                />
                <Route
                    path="/comparison"
                    element={
                        process && toBe ? (
                            <Comparison process={process} toBe={toBe} />
                        ) : (
                            <Navigate to="/" />
                        )
                    }
                />
            </Routes>
        </BrowserRouter>
    );
}