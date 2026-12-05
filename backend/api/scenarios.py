from fastapi import APIRouter

router = APIRouter()


@router.post("/compare")
async def compare_scenarios(payload: dict) -> dict:
    # TODO: подключить optimization.comparison
    return {
        "kpi_as_is": {
            "active_minutes": 0,
            "waiting_minutes": 0,
            "cycle_minutes": 0,
            "labor_hours": 0,
            "labor_cost_rub": 0,
        },
        "kpi_to_be": {
            "active_minutes": 0,
            "waiting_minutes": 0,
            "cycle_minutes": 0,
            "labor_hours": 0,
            "labor_cost_rub": 0,
        },
        "gross_saving_rub": 0,
        "active_saving_min_per_case": 0,
    }