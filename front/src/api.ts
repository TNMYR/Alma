import type { AnalysisResult, EffectResult, ProcessModel, ToBeModel } from "./types";

const BASE: string = import.meta.env.VITE_API_URL ?? "";

function errorText(data: any, status: number): string {
  if (Array.isArray(data?.errors)) return data.errors.join("\n");
  if (Array.isArray(data?.detail))
    return data.detail
      .map((d: any) => `${(d.loc ?? []).filter((p: any) => p !== "body").join(".")}: ${d.msg}`)
      .join("\n");
  if (typeof data?.detail === "string") return data.detail;
  return `Ошибка сервера (${status})`;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}/api/process${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error(`Сервер недоступен. Проверьте, что backend запущен${BASE ? `: ${BASE}` : ""}`);
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error(errorText(data, res.status));
  return data as T;
}

export const validateProcess = (p: unknown) =>
  post<{ ok: boolean; errors: string[] }>("/validate", p);
export const analyzeProcess = (p: ProcessModel) => post<AnalysisResult>("/analyze", p);
export const generateToBe = (p: ProcessModel) => post<ToBeModel>("/to_be", p);
export const compare = (process: ProcessModel, to_be: ToBeModel) =>
  post<EffectResult>("/compare", { process, to_be });
