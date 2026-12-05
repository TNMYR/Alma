import { useState } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Upload from "./pages/Upload";
import AsIs from "./pages/AsIs";
import Recommendations from "./pages/Recommendations";
import ToBe from "./pages/ToBe";
import Comparison from "./pages/Comparison";
import { StagesContext } from "./components";
import type { ProcessModel, AnalysisResult, ToBeModel } from "./types";

export default function App() {
  // process — неизменяемый снимок As-Is: ни одна страница его не меняет.
  const [process, setProcess] = useState<ProcessModel | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [toBe, setToBe] = useState<ToBeModel | null>(null);
  const [toBeBase, setToBeBase] = useState<ToBeModel | null>(null); // сценарий, как его сформировал backend

  const reachable = ["/"];
  if (process) reachable.push("/as-is");
  if (process && analysis) reachable.push("/recommendations");
  if (process && toBe) reachable.push("/to-be", "/comparison");

  return (
    <StagesContext.Provider value={reachable}>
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
                setToBeBase(null);
              }}
            />
          }
        />
        <Route
          path="/as-is"
          element={process ? <AsIs process={process} onAnalyzed={setAnalysis} /> : <Navigate to="/" />}
        />
        <Route
          path="/recommendations"
          element={
            process && analysis ? (
              <Recommendations
                process={process}
                analysis={analysis}
                onToBeCreated={(t) => {
                  setToBe(t);
                  setToBeBase(t);
                }}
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
              <ToBe
                process={process}
                toBe={toBe}
                onChange={setToBe}
                onReset={() => toBeBase && setToBe(toBeBase)}
              />
            ) : (
              <Navigate to="/" />
            )
          }
        />
        <Route
          path="/comparison"
          element={process && toBe ? <Comparison process={process} toBe={toBe} /> : <Navigate to="/" />}
        />
      </Routes>
    </BrowserRouter>
    </StagesContext.Provider>
  );
}
