import type { ProcessModel } from "./types";

/** Демо-пример. ID отличается от официального P001, чтобы их не путали. */
export const SAMPLE: ProcessModel = {
  process_id: "DEMO-001",
  name: "Согласование договора поставки (демо)",
  description: "Учебный пример: заявка проходит проверку, согласование и подписание.",
  monthly_volume: 400,
  hourly_cost_rub: 900,
  steps: [
    { step_id: "S1", name: "Ввод данных заявки", role: "Менеджер", action_type: "data_entry", processing_min: 12, waiting_min: 5, error_rate: 0.06, automation_policy: "allow", next_steps: ["S2"] },
    { step_id: "S2", name: "Проверка документов", role: "Юрист", action_type: "document_analysis", processing_min: 25, waiting_min: 45, error_rate: 0.03, automation_policy: "human_review", next_steps: ["S3"] },
    { step_id: "S3", name: "Согласование руководителем", role: "Руководитель", action_type: "approval", processing_min: 6, waiting_min: 120, error_rate: 0.01, automation_policy: "manual_only", next_steps: ["S4"] },
    { step_id: "S4", name: "Уведомление клиента", role: "Менеджер", action_type: "notification", processing_min: 4, waiting_min: 2, error_rate: 0.01, automation_policy: "allow", next_steps: [] },
  ],
};
