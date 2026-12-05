from typing import Any
from fastapi import APIRouter, Body
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, ValidationError
from backend.expert_system.analyzer import analyze
from backend.expert_system.contracts import ScenarioIn
from backend.models import EffectResult, Process
from backend.api.validator import validate_graph
from backend.optimization.effect_estimator import estimate_effect
from backend.optimization.scenario_validator import validate_scenario

router = APIRouter(prefix = "/api/process")

class CompareIn(BaseModel):
    model_config = ConfigDict(
        extra = 'forbid'
    )

    process: Process
    to_be: ScenarioIn


@router.post('/validate')
def validate_process(payload: Any = Body(...)) -> dict:
    try:
        Process.model_validate(payload)
        validate_graph(payload)
    except ValidationError as exc:
        return {
            "ok": False,
            "errors": [
                f"{_path(err['loc'])}: {err['msg']}" for err in exc.errors()
            ],
        }
    except ValueError as exc:
        return {"ok": False, "errors": [str(exc)]}

    return {"ok": True, "errors": []}

def _path(loc) -> str:
    out = ""
    for part in loc:
        if part == "body":
            continue
        out += f"[{part}]" if isinstance(part, int) else (f".{part}" if out else str(part))
    return out or "body"

@router.post('/analyze')
def analyze_process(process: Process):
    payload = process.model_dump(mode = 'json')

    try:
        validate_graph(payload)
    except ValueError as exc:
        return JSONResponse(status_code = 422, content={"ok": False, "errors": [str(exc)]})

    return analyze(payload)

@router.post("/compare", response_model=EffectResult)
def compare_process(body: CompareIn):
    try:
        return estimate_effect(
            as_is = body.process.model_dump(mode = "json"),
            scenario = body.to_be.model_dump(mode="json", exclude_none=True)
        )
    except ValueError as exc:
        return JSONResponse(
            status_code=422, 
            content = {
                'ok': False,
                'errors': [str(exc)]
            }

        )


@router.post('/to_be',response_model=ScenarioIn, response_model_exclude_none=True)
def generate_to_be(process: Process):
    proc = process.model_dump(mode="json")

    try:
        validate_graph(proc)

        scenario = _build_to_be(proc)

        validate_scenario(proc, scenario)

    except ValueError as exc:
        return JSONResponse(
            status_code = 422,
            content= {
                "ok": False,
                "errors": [str(exc)]
            }
        )

    return scenario


def _build_to_be(proc: dict) -> dict:
    recs = analyze(proc)['recommendations']['recommendations']

    overrides = []

    for r in recs:
        changed = (
            r['active_after_min'] != r['active_before_min']
            or r['waiting_after_assumption_min'] is not None
        )
        if not changed:                       
            continue

        override = {
            'step_id': r['step_id'],
            'technology': r['technology'],
            'rationale': r['problem'] or 'Этап не требует изменений.',
        }

        if r['active_after_min'] != r['active_before_min']:
            override['processing_min'] = r['active_after_min']
            override['processing_assumption'] = r['processing_assumption']   

        if r['waiting_after_assumption_min'] is not None:
            override['waiting_min'] = r['waiting_after_assumption_min']
            override['waiting_assumption'] = r['waiting_assumption']         

        if r['human_control']:
            override['human_control'] = r['human_control']

        overrides.append(override)

    return {
        "scenario_id": f'auto-{proc['process_id']}',
        "process_id": proc["process_id"],
        "name" : f"To-Be по рекомендациям - {proc['name']}",
        "note": "Допущения сгенерированы детерминированно; проверьте перед применением",
        "step_overrides": overrides,
    }
