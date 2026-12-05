from fastapi import APIRouter

router = APIRouter()


@router.post("/analyze")
async def analyze_process(payload: dict) -> dict:
    # TODO: подключить expert_system.analyzer
    return {
        "process_id": payload.get("process_id", "unknown"),
        "problems": [],
        "no_changes_needed": True,
        "no_changes_reason": "Заглушка: анализ ещё не подключён",
        "kpi_as_is": {
            "active_minutes": 0,
            "waiting_minutes": 0,
            "cycle_minutes": 0,
            "labor_hours": 0,
            "labor_cost_rub": 0,
        },
    }