import type {
    ProcessModel,
    AnalysisResult,
    ToBeModel,
    ComparisonResult,
} from "../types";

const BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
    const res = await fetch(`${BASE}${path}`, {
        headers: { "Content-Type": "application/json" },
        ...init,
    });
    if (!res.ok) {
        const text = await res.text();
        throw new Error(`API error ${res.status}: ${text}`);
    }
    return res.json() as Promise<T>;
}

export const api = {
    uploadProcess: (process: ProcessModel) =>
        request<{ ok: boolean; errors?: string[] }>("/api/process/validate", {
            method: "POST",
            body: JSON.stringify(process),
        }),

    analyze: (process: ProcessModel) =>
        request<AnalysisResult>("/api/process/analyze", {
            method: "POST",
            body: JSON.stringify(process),
        }),

    compare: (process: ProcessModel, toBe: ToBeModel) =>
        request<ComparisonResult>("/api/process/compare", {
            method: "POST",
            body: JSON.stringify({ process, to_be: toBe }),
        }),
};