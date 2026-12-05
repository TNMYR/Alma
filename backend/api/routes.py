from typing import Any
from fastapi import APIRouter, Body
from pydantic import ValidationError
from backend.models import Process
from backend.api.validator import valiadate_graph

router = APIRouter(prefix = "/api/process")

@router.post('/validate')
def validate_process(payload: Any = Body(...)) -> dict:
    try:
        Process.model_validate(payload)
        valiadate_graph(payload)
    except ValidationError as exc:
        err = exc.errors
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